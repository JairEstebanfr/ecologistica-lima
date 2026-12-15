"""Servicio de optimización: lee la BD, ejecuta el algoritmo genético y guarda el plan."""
from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Pedido, PlanRuta, Vehiculo
from app.optimizer.entorno import puede_circular, ultimo_digito
from app.optimizer.genetico import resolver


class ErrorOptimizacion(Exception):
    """Error de negocio (no hay datos suficientes para optimizar)."""


def _minutos(hora) -> int:
    return hora.hour * 60 + hora.minute


def generar_plan(db: Session, fecha: date, hora_salida_min: int, tiempo_max_s: float,
                 semilla: Optional[int]) -> PlanRuta:
    # 1) Vehículos activos que pueden circular ese día (restricción por último dígito de placa)
    activos = db.scalars(select(Vehiculo).where(Vehiculo.activo.is_(True)).order_by(Vehiculo.id)).all()
    disponibles, excluidos = [], []
    for v in activos:
        if puede_circular(v.placa, fecha):
            disponibles.append(v)
        else:
            excluidos.append({
                "placa": v.placa,
                "motivo": f"Restricción vehicular: placa terminada en {ultimo_digito(v.placa)} "
                          f"no circula este día",
            })
    if not disponibles:
        raise ErrorOptimizacion("No hay vehículos disponibles para la fecha indicada")

    # 2) Pedidos por entregar
    pedidos = db.scalars(
        select(Pedido).where(Pedido.estado.in_(("pendiente", "asignado"))).order_by(Pedido.id)
    ).all()
    if not pedidos:
        raise ErrorOptimizacion("No hay pedidos pendientes para optimizar")

    datos_pedidos = [{
        "id": p.id, "cliente_id": p.cliente_id, "direccion": p.direccion, "referencia": p.referencia,
        "lat": p.lat, "lon": p.lon, "peso_kg": p.peso_kg,
        "ventana_inicio": _minutos(p.ventana_inicio), "ventana_fin": _minutos(p.ventana_fin),
        "prioridad": p.prioridad, "tipo_producto": p.tipo_producto,
    } for p in pedidos]
    datos_vehiculos = [{
        "id": v.id, "placa": v.placa, "tipo": v.tipo, "capacidad_kg": v.capacidad_kg,
        "consumo_km_l": v.consumo_km_l, "factor_emision_kg_km": v.factor_emision_kg_km,
        "restriccion_centro_historico": v.restriccion_centro_historico,
    } for v in disponibles]

    # 3) Optimizar y guardar
    resultado = resolver(datos_pedidos, datos_vehiculos, hora_salida_min=hora_salida_min,
                         tiempo_max_s=tiempo_max_s, semilla=semilla)
    resultado["fecha"] = fecha.isoformat()
    resultado["vehiculos_excluidos"] = excluidos
    resultado["vehiculos_disponibles"] = len(disponibles)

    plan = PlanRuta(
        fecha=fecha,
        tiempo_calculo_s=resultado["optimizacion"]["tiempo_calculo_s"],
        distancia_total_km=resultado["resumen"]["distancia_total_km"],
        co2_kg=resultado["resumen"]["co2_kg"],
        costo_total=resultado["resumen"]["costo_operativo_total"],
        resultado=resultado,
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan
