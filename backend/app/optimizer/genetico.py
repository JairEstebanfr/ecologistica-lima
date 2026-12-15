"""Motor de optimización de rutas (RF-03): Algoritmo Genético para VRPTW + Green VRP.

Representación del cromosoma:
  - perm:  orden en que se visitan todos los pedidos ("tour gigante").
  - orden: orden en que se usan los vehículos disponibles.
Decodificación: se recorre el tour gigante y se corta la ruta (se pasa al siguiente
vehículo) cuando agregar el pedido violaría capacidad, ventana de tiempo (más de
TOLERANCIA_CORTE_MIN de tardanza) o la jornada máxima del conductor.

Función objetivo (S/, se minimiza): costo fijo por vehículo usado (sueldo diario) +
combustible + mantenimiento + costo sombra del CO2 + penalidad por tardanza (ponderada
por prioridad) + penalidad por tramos en zonas de riesgo + penalidades por violar
capacidad / jornada / restricción del Centro Histórico.
"""
import math
import random
import time
from typing import Dict, List, Optional, Tuple

from app import config as cfg
from app.optimizer.entorno import (
    en_centro_historico, hhmm, matriz_distancias, matriz_riesgo, nivel_trafico, tabla_factores,
)


class _Problema:
    """Datos del problema precalculados como listas de Python (más rápidas que numpy en bucles)."""

    def __init__(self, pedidos: List[dict], vehiculos: List[dict], hora_salida_min: int):
        self.pedidos = pedidos
        self.vehiculos = vehiculos
        self.n = len(pedidos)
        self.m = len(vehiculos)
        self.t0 = float(hora_salida_min)
        deposito = (cfg.DEPOSITO["lat"], cfg.DEPOSITO["lon"])
        coords = [deposito] + [(p["lat"], p["lon"]) for p in pedidos]
        self.coords = coords
        self.D = matriz_distancias(coords).tolist()
        self.R = matriz_riesgo(coords).tolist()
        self.F = tabla_factores()
        self.kmin = 60.0 / cfg.VELOCIDAD_BASE_KMH           # minutos por km a velocidad base
        # Índice 0 = depósito; 1..n = pedidos
        self.a = [0.0] + [float(p["ventana_inicio"]) for p in pedidos]
        self.b = [1e9] + [float(p["ventana_fin"]) for p in pedidos]
        self.peso = [0.0] + [float(p["peso_kg"]) for p in pedidos]
        self.w = [0.0] + [cfg.PESO_PRIORIDAD.get(p["prioridad"], 1.0) for p in pedidos]
        self.centro = [False] + [en_centro_historico(p["lat"], p["lon"]) for p in pedidos]
        # Vehículos
        self.cap = [float(v["capacidad_kg"]) for v in vehiculos]
        self.lpk = [1.0 / float(v["consumo_km_l"]) for v in vehiculos]
        self.co2pk = [float(v["factor_emision_kg_km"]) for v in vehiculos]
        self.restr_centro = [bool(v.get("restriccion_centro_historico")) for v in vehiculos]
        self.cpk = [
            self.lpk[i] * cfg.PRECIO_DIESEL_LITRO + cfg.COSTO_MANTENIMIENTO_KM
            + cfg.PRECIO_SOMBRA_CO2_KG * self.co2pk[i]
            for i in range(self.m)
        ]

    # ------------------------------------------------------------------
    def decodificar(self, perm: List[int], orden: List[int], detalle: bool = False):
        """Construye las rutas a partir del cromosoma.

        Devuelve el costo total (S/). Con detalle=True devuelve (costo, lista_de_rutas).
        """
        D, R, F, a, b = self.D, self.R, self.F, self.a, self.b
        peso, w, centro = self.peso, self.w, self.centro
        kmin, serv = self.kmin, cfg.TIEMPO_SERVICIO_MIN
        tol, jmax = cfg.TOLERANCIA_CORTE_MIN, cfg.JORNADA_MAX_MIN
        cmax, desc = cfg.CONDUCCION_CONTINUA_MAX_MIN, cfg.DESCANSO_MIN
        cierre = cfg.HORA_CIERRE_MIN
        pen_t, pen_kg = cfg.PENALIDAD_TARDANZA_MIN, cfg.PENALIDAD_EXCESO_KG
        pen_tiempo, pen_centro = cfg.PENALIDAD_EXCESO_TIEMPO_MIN, cfg.PENALIDAD_CENTRO_HISTORICO
        fijo = cfg.COSTO_FIJO_VEHICULO_DIA
        nveh = len(orden)
        t0 = self.t0

        total = 0.0
        rutas = []
        k = 0
        v = orden[0]
        # Estado de la ruta abierta
        pos, t, cond, cond_tot, carga, km = 0, t0, 0.0, 0.0, 0.0, 0.0
        n_par, t_ini = 0, t0
        riesgo = pen_tard = pen_cen = 0.0
        paradas = []
        descansos = 0

        for c in perm:
            while True:
                d = D[pos][c]
                if n_par == 0:
                    # Salida diferida: el conductor sale justo a tiempo, sin esperar en el cliente
                    viaje = d * kmin * F[min(int(t0), 1439)]
                    dep = max(t0, a[c] - viaje)
                    viaje = d * kmin * F[min(int(dep), 1439)]
                    t_sal, cond_l, desc_hecho = dep, 0.0, False
                    t_ruta0 = dep
                else:
                    viaje = d * kmin * F[min(int(t), 1439)]
                    t_sal, cond_l, desc_hecho = t, cond, False
                    if cond_l + viaje > cmax:           # descanso obligatorio de 1 h cada 4 h
                        t_sal += desc
                        cond_l = 0.0
                        desc_hecho = True
                    t_ruta0 = t_ini
                llegada = t_sal + viaje
                ini = llegada if llegada > a[c] else a[c]
                tard = ini - b[c]
                vret = D[c][0] * kmin * F[min(int(ini + serv), 1439)]
                fin = ini + serv + vret
                factible = (
                    carga + peso[c] <= self.cap[v]
                    and tard <= tol
                    and (fin - t_ruta0) <= jmax
                    and fin <= cierre
                )
                if factible or n_par == 0 or k + 1 >= nveh:
                    break
                # Cerrar la ruta actual (regreso al depósito) y abrir la del siguiente vehículo
                total += self._cerrar(v, pos, t, cond, cond_tot, carga, km, t_ini, riesgo, pen_tard,
                                      pen_cen, n_par, paradas, descansos, rutas, detalle)
                k += 1
                v = orden[k]
                pos, t, cond, cond_tot, carga, km = 0, t0, 0.0, 0.0, 0.0, 0.0
                n_par, t_ini = 0, t0
                riesgo = pen_tard = pen_cen = 0.0
                paradas = []
                descansos = 0

            # Confirmar la parada c en la ruta actual
            if n_par == 0:
                t_ini = t_ruta0
                cond_tot = 0.0
            if desc_hecho:
                descansos += 1
            km += d
            cond = cond_l + viaje
            cond_tot += viaje
            carga += peso[c]
            if tard > 0:
                pen_tard += tard * pen_t * w[c]
            riesgo += R[pos][c]
            if centro[c] and self.restr_centro[v]:
                pen_cen += pen_centro
            if detalle:
                paradas.append({
                    "c": c, "salida": t_sal, "llegada": llegada, "inicio": ini,
                    "tardanza": tard if tard > 0 else 0.0, "d": d, "viaje": viaje,
                    "factor": F[min(int(t_sal), 1439)], "riesgo": R[pos][c] > 0,
                    "descanso": desc_hecho,
                })
            t = ini + serv
            pos = c
            n_par += 1

        if n_par > 0:
            total += self._cerrar(v, pos, t, cond, cond_tot, carga, km, t_ini, riesgo, pen_tard,
                                  pen_cen, n_par, paradas, descansos, rutas, detalle)
        return (total, rutas) if detalle else total

    def _cerrar(self, v, pos, t, cond, cond_tot, carga, km, t_ini, riesgo, pen_tard, pen_cen,
                n_par, paradas, descansos, rutas, detalle) -> float:
        """Suma el regreso al depósito y devuelve el costo de la ruta."""
        d0 = self.D[pos][0]
        viaje = d0 * self.kmin * self.F[min(int(t), 1439)]
        t_sal, desc_hecho = t, False
        if cond + viaje > cfg.CONDUCCION_CONTINUA_MAX_MIN:
            t_sal += cfg.DESCANSO_MIN
            desc_hecho = True
        t_fin = t_sal + viaje
        km_total = km + d0
        riesgo_total = riesgo + self.R[pos][0]
        duracion = t_fin - t_ini
        exceso_t = max(0.0, duracion - cfg.JORNADA_MAX_MIN) + max(0.0, t_fin - cfg.HORA_CIERRE_MIN)
        exceso_kg = max(0.0, carga - self.cap[v])
        costo = (
            cfg.COSTO_FIJO_VEHICULO_DIA + km_total * self.cpk[v] + riesgo_total + pen_tard + pen_cen
            + exceso_kg * cfg.PENALIDAD_EXCESO_KG + exceso_t * cfg.PENALIDAD_EXCESO_TIEMPO_MIN
        )
        if detalle:
            rutas.append({
                "v": v, "paradas": paradas, "km": km_total, "t_ini": t_ini, "t_fin": t_fin,
                "carga": carga, "retorno": {"d": d0, "viaje": viaje, "salida": t_sal,
                                            "factor": self.F[min(int(t_sal), 1439)],
                                            "riesgo": self.R[pos][0] > 0, "descanso": desc_hecho},
                "descansos": descansos + (1 if desc_hecho else 0),
                "exceso_kg": exceso_kg, "exceso_t": exceso_t,
            })
        return costo


# =====================================================================
# Operadores genéticos
# =====================================================================
def _ox(p1: List[int], p2: List[int], rng: random.Random) -> List[int]:
    """Cruce de orden (OX): conserva un segmento del padre 1 y completa con el orden del padre 2."""
    n = len(p1)
    if n < 3:
        return p1[:]
    i, j = sorted(rng.sample(range(n), 2))
    segmento = p1[i:j + 1]
    usados = set(segmento)
    resto = [g for g in p2 if g not in usados]
    return resto[:i] + segmento + resto[i:]


def _mutar(perm: List[int], rng: random.Random) -> None:
    """Mutación in situ: intercambio, inversión (2-opt) o inserción."""
    n = len(perm)
    if n < 3:
        return
    tipo = rng.random()
    i, j = sorted(rng.sample(range(n), 2))
    if tipo < 0.34:
        perm[i], perm[j] = perm[j], perm[i]
    elif tipo < 0.67:
        perm[i:j + 1] = perm[i:j + 1][::-1]
    else:
        perm.insert(j, perm.pop(i))


def _torneo(poblacion: list, rng: random.Random, k: int = 3):
    return min(rng.sample(poblacion, min(k, len(poblacion))), key=lambda x: x[0])


def _semillas(prob: _Problema) -> List[List[int]]:
    """Soluciones iniciales heurísticas: barrido angular, ventanas de tiempo y vecino más cercano."""
    n = prob.n
    clientes = list(range(1, n + 1))
    lat0, lon0 = prob.coords[0]

    def angulo(c):
        return math.atan2(prob.coords[c][0] - lat0, prob.coords[c][1] - lon0)

    barrido = sorted(clientes, key=angulo)
    por_ventana = sorted(clientes, key=lambda c: (prob.a[c], angulo(c)))
    # Cubetas de 2 h por inicio de ventana y barrido dentro de cada cubeta
    mixta = sorted(clientes, key=lambda c: (int(prob.a[c] // 120), angulo(c)))
    # Vecino más cercano desde el depósito
    pendientes, actual, vecino = set(clientes), 0, []
    while pendientes:
        sig = min(pendientes, key=lambda c: prob.D[actual][c])
        vecino.append(sig)
        pendientes.remove(sig)
        actual = sig
    return [barrido, por_ventana, mixta, vecino]


def _orden_vehiculos_inicial(prob: _Problema) -> List[int]:
    """Primero los vehículos grandes y eficientes; las motos (poca capacidad) al final."""
    return sorted(range(prob.m), key=lambda i: (prob.cap[i] < 200, prob.cpk[i]))


# =====================================================================
# Algoritmo principal
# =====================================================================
def _evolucionar(prob: _Problema, tiempo_max_s: float, tam_pob: int, rng: random.Random):
    inicio = time.perf_counter()
    limite = inicio + tiempo_max_s
    n, m = prob.n, prob.m
    base_orden = _orden_vehiculos_inicial(prob)

    poblacion = []

    def agregar(perm, orden):
        poblacion.append([prob.decodificar(perm, orden), perm, orden])

    # Población inicial: semillas heurísticas, variaciones y soluciones aleatorias
    semillas = _semillas(prob)
    for s in semillas:
        agregar(s[:], base_orden[:])
    while len(poblacion) < tam_pob:
        if rng.random() < 0.7:
            perm = rng.choice(semillas)[:]
            for _ in range(rng.randint(1, 8)):
                _mutar(perm, rng)
        else:
            perm = list(range(1, n + 1))
            rng.shuffle(perm)
        orden = base_orden[:]
        if m > 1 and rng.random() < 0.5:
            i, j = rng.sample(range(m), 2)
            orden[i], orden[j] = orden[j], orden[i]
        agregar(perm, orden)

    poblacion.sort(key=lambda x: x[0])
    elite = max(2, tam_pob // 20)
    generaciones, sin_mejora, mejor_hist = 0, 0, poblacion[0][0]
    historial = [(0.0, mejor_hist)]
    t_busqueda = inicio + tiempo_max_s * 0.85   # el 15 % final se usa para refinar

    while time.perf_counter() < t_busqueda:
        nueva = [x[:] for x in poblacion[:elite]]
        prob_mut = 0.5 if sin_mejora < 30 else 0.9    # más exploración si se estanca
        while len(nueva) < tam_pob:
            p1, p2 = _torneo(poblacion, rng), _torneo(poblacion, rng)
            perm = _ox(p1[1], p2[1], rng) if rng.random() < 0.9 else p1[1][:]
            orden = _ox(p1[2], p2[2], rng) if (m > 2 and rng.random() < 0.5) else p1[2][:]
            if rng.random() < prob_mut:
                _mutar(perm, rng)
                if rng.random() < 0.5:
                    _mutar(perm, rng)
            if m > 1 and rng.random() < 0.2:
                i, j = rng.sample(range(m), 2)
                orden[i], orden[j] = orden[j], orden[i]
            nueva.append([prob.decodificar(perm, orden), perm, orden])
        poblacion = sorted(nueva, key=lambda x: x[0])
        generaciones += 1
        if poblacion[0][0] < mejor_hist - 1e-6:
            mejor_hist, sin_mejora = poblacion[0][0], 0
            historial.append((time.perf_counter() - inicio, mejor_hist))
        else:
            sin_mejora += 1

    # Refinamiento final: búsqueda local (solo se aceptan mejoras) sobre la mejor solución
    mejor = poblacion[0]
    while time.perf_counter() < limite:
        perm = mejor[1][:]
        orden = mejor[2][:]
        _mutar(perm, rng)
        if m > 1 and rng.random() < 0.1:
            i, j = rng.sample(range(m), 2)
            orden[i], orden[j] = orden[j], orden[i]
        costo = prob.decodificar(perm, orden)
        if costo < mejor[0]:
            mejor = [costo, perm, orden]
            historial.append((time.perf_counter() - inicio, costo))
    return mejor, generaciones, historial


# =====================================================================
# Resultados (rutas, métricas, comparación con ruta secuencial)
# =====================================================================
def _construir_resultado(prob: _Problema, rutas_brutas: list) -> dict:
    """Convierte las rutas decodificadas en un diccionario listo para la API."""
    rutas = []
    tot = {"km": 0.0, "min": 0.0, "litros": 0.0, "co2": 0.0, "c_comb": 0.0, "c_mant": 0.0,
           "c_cond": 0.0, "pen_tard": 0.0, "entregas": 0, "a_tiempo": 0, "tardanza_min": 0.0,
           "exceso_kg": 0.0, "exceso_t": 0.0}
    for idx, r in enumerate(rutas_brutas, start=1):
        v = r["v"]
        veh = prob.vehiculos[v]
        litros = r["km"] * prob.lpk[v]
        co2 = r["km"] * prob.co2pk[v]
        paradas = []
        trazado = [[prob.coords[0][0], prob.coords[0][1]]]
        pen_tard_ruta = 0.0
        for orden_p, p in enumerate(r["paradas"], start=1):
            ped = prob.pedidos[p["c"] - 1]
            trazado.append([ped["lat"], ped["lon"]])
            a_tiempo = p["tardanza"] <= 0.5
            pen_tard_ruta += p["tardanza"] * cfg.PENALIDAD_TARDANZA_MIN * prob.w[p["c"]]
            tot["entregas"] += 1
            tot["a_tiempo"] += 1 if a_tiempo else 0
            tot["tardanza_min"] += p["tardanza"]
            paradas.append({
                "orden": orden_p, "pedido_id": ped["id"], "cliente_id": ped.get("cliente_id"),
                "direccion": ped.get("direccion"), "referencia": ped.get("referencia"),
                "prioridad": ped["prioridad"], "lat": ped["lat"], "lon": ped["lon"],
                "peso_kg": ped["peso_kg"],
                "ventana": f"{hhmm(ped['ventana_inicio'])}-{hhmm(ped['ventana_fin'])}",
                "salida_tramo": hhmm(p["salida"]), "llegada": hhmm(p["llegada"]),
                "inicio_servicio": hhmm(p["inicio"]), "espera_min": round(p["inicio"] - p["llegada"], 1),
                "tardanza_min": round(p["tardanza"], 1), "a_tiempo": a_tiempo,
                "tramo_km": round(p["d"], 2), "tramo_min": round(p["viaje"], 1),
                "congestion": nivel_trafico(p["factor"]), "zona_riesgo": p["riesgo"],
                "descanso_antes": p["descanso"],
            })
        trazado.append([prob.coords[0][0], prob.coords[0][1]])
        ret = r["retorno"]
        duracion = r["t_fin"] - r["t_ini"]
        tot["km"] += r["km"]
        tot["min"] += duracion
        tot["litros"] += litros
        tot["co2"] += co2
        tot["c_comb"] += litros * cfg.PRECIO_DIESEL_LITRO
        tot["c_mant"] += r["km"] * cfg.COSTO_MANTENIMIENTO_KM
        tot["c_cond"] += cfg.COSTO_FIJO_VEHICULO_DIA
        tot["pen_tard"] += pen_tard_ruta
        tot["exceso_kg"] += r["exceso_kg"]
        tot["exceso_t"] += r["exceso_t"]
        rutas.append({
            "ruta": idx,
            "vehiculo": {"id": veh["id"], "placa": veh["placa"], "tipo": veh["tipo"],
                         "capacidad_kg": veh["capacidad_kg"]},
            "salida_deposito": hhmm(r["t_ini"]), "regreso_deposito": hhmm(r["t_fin"]),
            "duracion_min": round(duracion, 1), "distancia_km": round(r["km"], 2),
            "carga_kg": round(r["carga"], 1), "ocupacion_pct": round(100 * r["carga"] / veh["capacidad_kg"], 1),
            "combustible_l": round(litros, 2), "co2_kg": round(co2, 2),
            "descansos": r["descansos"], "num_paradas": len(paradas), "paradas": paradas,
            "retorno": {"tramo_km": round(ret["d"], 2), "tramo_min": round(ret["viaje"], 1),
                        "congestion": nivel_trafico(ret["factor"])},
            "trazado": trazado,
        })
    costo_oper = tot["c_comb"] + tot["c_mant"] + tot["c_cond"] + tot["pen_tard"]
    resumen = {
        "vehiculos_usados": len(rutas),
        "entregas": tot["entregas"],
        "distancia_total_km": round(tot["km"], 2),
        "tiempo_total_min": round(tot["min"], 1),
        "combustible_l": round(tot["litros"], 2),
        "co2_kg": round(tot["co2"], 2),
        "costo_combustible": round(tot["c_comb"], 2),
        "costo_mantenimiento": round(tot["c_mant"], 2),
        "costo_conductores": round(tot["c_cond"], 2),
        "penalidad_tardanza": round(tot["pen_tard"], 2),
        "costo_operativo_total": round(costo_oper, 2),
        "cumplimiento_ventanas_pct": round(100 * tot["a_tiempo"] / max(1, tot["entregas"]), 1),
        "entregas_tardias": tot["entregas"] - tot["a_tiempo"],
        "tardanza_total_min": round(tot["tardanza_min"], 1),
        "exceso_capacidad_kg": round(tot["exceso_kg"], 1),
        "exceso_jornada_min": round(tot["exceso_t"], 1),
        "factible": tot["exceso_kg"] < 0.01 and tot["exceso_t"] < 0.01,
    }
    return {"resumen": resumen, "rutas": rutas}


def resolver(pedidos: List[dict], vehiculos: List[dict], hora_salida_min: int = cfg.HORA_SALIDA_MIN,
             tiempo_max_s: float = cfg.OPT_TIEMPO_MAX_S, semilla: Optional[int] = None,
             tam_pob: int = cfg.OPT_POBLACION) -> dict:
    """Optimiza las rutas del día.

    pedidos:   dicts con id, lat, lon, peso_kg, ventana_inicio/ventana_fin (minutos desde 00:00),
               prioridad, y opcionalmente cliente_id, direccion, referencia.
    vehiculos: dicts con id, placa, tipo, capacidad_kg, consumo_km_l, factor_emision_kg_km,
               restriccion_centro_historico.
    """
    if not pedidos or not vehiculos:
        raise ValueError("Se necesita al menos un pedido y un vehículo disponible")
    inicio = time.perf_counter()
    rng = random.Random(semilla)
    prob = _Problema(pedidos, vehiculos, hora_salida_min)

    # Línea base: ruta secuencial (pedidos en orden de registro, vehículos en el orden dado)
    perm_base = list(range(1, prob.n + 1))
    orden_base = list(range(prob.m))
    costo_base, rutas_base = prob.decodificar(perm_base, orden_base, detalle=True)
    base = _construir_resultado(prob, rutas_base)

    mejor, generaciones, historial = _evolucionar(prob, tiempo_max_s, tam_pob, rng)
    costo, rutas_opt = prob.decodificar(mejor[1], mejor[2], detalle=True)
    opt = _construir_resultado(prob, rutas_opt)
    tiempo_calculo = time.perf_counter() - inicio

    ro, rb = opt["resumen"], base["resumen"]
    co2_ahorrado = max(0.0, rb["co2_kg"] - ro["co2_kg"])
    # Ahorro "variable" = combustible + mantenimiento (depende solo de los km recorridos)
    var_base = rb["costo_combustible"] + rb["costo_mantenimiento"]
    var_opt = ro["costo_combustible"] + ro["costo_mantenimiento"]
    comparacion = {
        "base": "Ruta secuencial: pedidos en orden de registro, sin optimizar",
        "distancia_base_km": rb["distancia_total_km"], "co2_base_kg": rb["co2_kg"],
        "combustible_base_l": rb["combustible_l"], "costo_variable_base": round(var_base, 2),
        "cumplimiento_base_pct": rb["cumplimiento_ventanas_pct"],
        "penalidad_base": rb["penalidad_tardanza"],
        "ahorro_km": round(rb["distancia_total_km"] - ro["distancia_total_km"], 2),
        "ahorro_km_pct": round(100 * (1 - ro["distancia_total_km"] / rb["distancia_total_km"]), 1)
        if rb["distancia_total_km"] else 0.0,
        "ahorro_co2_kg": round(co2_ahorrado, 2),
        "ahorro_co2_pct": round(100 * co2_ahorrado / rb["co2_kg"], 1) if rb["co2_kg"] else 0.0,
        "ahorro_combustible_l": round(rb["combustible_l"] - ro["combustible_l"], 2),
        "ahorro_combustible_soles": round(rb["costo_combustible"] - ro["costo_combustible"], 2),
        "ahorro_variable_soles": round(var_base - var_opt, 2),
        "ahorro_variable_pct": round(100 * (1 - var_opt / var_base), 1) if var_base else 0.0,
        "penalidad_evitada_soles": round(rb["penalidad_tardanza"] - ro["penalidad_tardanza"], 2),
        "arboles_equivalentes": round(co2_ahorrado / cfg.KG_CO2_POR_ARBOL_ANIO, 2),
    }
    return {
        "resumen": ro, "comparacion_secuencial": comparacion, "rutas": opt["rutas"],
        "optimizacion": {
            "algoritmo": "Algoritmo Genético (tour gigante + corte por capacidad, ventanas y jornada)",
            "poblacion": tam_pob, "generaciones": generaciones,
            "tiempo_calculo_s": round(tiempo_calculo, 2), "tiempo_limite_s": tiempo_max_s,
            "costo_objetivo": round(costo, 2), "costo_objetivo_base": round(costo_base, 2),
            "hora_salida_min": hhmm(hora_salida_min), "semilla": semilla,
            "convergencia": [{"t_s": round(t, 2), "costo": round(c, 2)} for t, c in historial[-30:]],
        },
    }
