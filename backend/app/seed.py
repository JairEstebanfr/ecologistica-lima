"""Carga datos de prueba de DistriRápido: 15 vehículos y 150 pedidos.

Uso (desde backend/, con el entorno activado):  python -m app.seed
Reinicia vehículos y pedidos cada vez. La semilla fija hace los datos reproducibles.

SUPUESTOS (documentados en doc/01): los centros de distrito son coordenadas
aproximadas; las placas son ficticias; los nombres de bodegas son inventados.
"""
import random
from datetime import time

from sqlalchemy import delete

from app.config import FACTOR_EMISION_DIESEL_KG_L, FACTOR_EMISION_GASOLINA_KG_L
from app.database import Base, SessionLocal, engine
from app.models import Pedido, Vehiculo

random.seed(2026)

# Centro aproximado (lat, lon), dispersión en grados (~1.1 km por 0.01) y % de pedidos
DISTRITOS = {
    "San Juan de Lurigancho": {"centro": (-11.9850, -77.0030), "sigma": 0.014, "peso": 45},
    "El Agustino": {"centro": (-12.0435, -77.0105), "sigma": 0.008, "peso": 15},
    "Santa Anita": {"centro": (-12.0440, -76.9710), "sigma": 0.008, "peso": 15},
    "Ate": {"centro": (-12.0260, -76.9200), "sigma": 0.014, "peso": 25},
}

AVENIDAS = {
    "San Juan de Lurigancho": [
        "Av. Próceres de la Independencia", "Av. Canto Grande", "Av. Gran Chimú", "Av. Wiesse",
    ],
    "El Agustino": ["Av. Riva Agüero", "Av. Nicolás Ayllón", "Av. Ramón Castilla"],
    "Santa Anita": ["Av. Los Ficus", "Av. Carretera Central", "Av. Separadora Industrial"],
    "Ate": ["Av. Nicolás Ayllón", "Av. Separadora Industrial", "Av. Carretera Central",
            "Av. Javier Prado Este"],
}

NEGOCIOS = ["El Ahorro", "Doña Rosa", "San Martín", "La Esquina", "El Buen Precio",
            "Los Andes", "Mi Marqueta", "La Económica"]
REFERENCIAS = ["frente a la bodega '{n}'", "al costado del minimarket '{n}'",
               "a una cuadra del mercado", "cerca al paradero", "al lado de la farmacia",
               "frente al parque", "por el colegio", "a espaldas del grifo"]

# (placa, tipo, capacidad_kg, km/L, año, restringido en Centro Histórico)
FLOTA = [
    ("BQK-410", "camioneta", 900, 10.5, 2019, False),
    ("C7M-253", "camioneta", 900, 10.0, 2018, False),
    ("D2F-871", "camioneta", 1000, 9.5, 2016, False),
    ("ABH-306", "camioneta", 1000, 9.0, 2014, False),
    ("V5R-142", "camioneta", 800, 8.5, 2012, False),
    ("BNT-598", "camioneta", 1000, 9.8, 2017, False),
    ("A9L-764", "camioneta", 900, 8.0, 2010, True),
    ("CKP-025", "camioneta", 1000, 10.2, 2020, False),
    ("B3W-687", "camioneta", 800, 7.5, 2009, True),
    ("D8Q-319", "camioneta", 1000, 9.6, 2015, False),
    ("F1X-492", "camioneta", 900, 10.8, 2021, False),
    ("BYZ-870", "camioneta", 1000, 8.8, 2013, False),
    ("A4N-536", "furgon", 1800, 6.5, 2011, True),
    ("CMD-901", "furgon", 1800, 7.0, 2018, False),
    ("EQ2-147", "moto", 80, 35.0, 2022, False),   # gasolina
]


def crear_vehiculos() -> list[Vehiculo]:
    vehiculos = []
    for placa, tipo, cap, consumo, anio, restr in FLOTA:
        factor_l = FACTOR_EMISION_GASOLINA_KG_L if tipo == "moto" else FACTOR_EMISION_DIESEL_KG_L
        vehiculos.append(Vehiculo(
            placa=placa, tipo=tipo, capacidad_kg=cap, consumo_km_l=consumo,
            factor_emision_kg_km=round(factor_l / consumo, 4),
            anio_fabricacion=anio, restriccion_centro_historico=restr, activo=True,
        ))
    return vehiculos


def crear_pedidos(cantidad: int = 150) -> list[Pedido]:
    nombres = list(DISTRITOS)
    pesos = [DISTRITOS[d]["peso"] for d in nombres]
    pedidos = []
    for i in range(1, cantidad + 1):
        distrito = random.choices(nombres, weights=pesos)[0]
        datos = DISTRITOS[distrito]
        lat = round(random.gauss(datos["centro"][0], datos["sigma"]), 6)
        lon = round(random.gauss(datos["centro"][1], datos["sigma"]), 6)

        # Dirección sin nomenclatura estándar (50 %) o con avenida
        if random.random() < 0.5:
            direccion = (f"Altura de la cuadra {random.randint(5, 30)}, Mz. "
                         f"{random.choice('ABCDEFGHJKLM')}, Lote {random.randint(1, 30)} - {distrito}")
        else:
            direccion = f"{random.choice(AVENIDAS[distrito])} cdra. {random.randint(1, 25)} - {distrito}"
        referencia = random.choice(REFERENCIAS).format(n=random.choice(NEGOCIOS))

        prioridad = random.choices(["express", "estandar", "economico"], weights=[15, 60, 25])[0]
        producto = random.choices(["perecedero", "no_perecedero"], weights=[30, 70])[0]
        peso = round(random.uniform(5, 60), 1)
        volumen = round(peso / random.uniform(150, 400), 3)

        # Ventanas: bodegas atienden de 6:00 a 21:00; express = ventanas más cortas
        duracion = random.choice([90, 120]) if prioridad == "express" else random.choice([120, 180, 240])
        inicio = random.choice(range(7 * 60, 15 * 60, 30))
        fin = min(inicio + duracion, 20 * 60)

        pedidos.append(Pedido(
            cliente_id=f"CLI-{i:04d}", direccion=direccion, referencia=referencia,
            lat=lat, lon=lon, peso_kg=peso, volumen_m3=volumen,
            ventana_inicio=time(inicio // 60, inicio % 60), ventana_fin=time(fin // 60, fin % 60),
            prioridad=prioridad, tipo_producto=producto, estado="pendiente",
        ))
    return pedidos


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        db.execute(delete(Pedido))
        db.execute(delete(Vehiculo))
        vehiculos, pedidos = crear_vehiculos(), crear_pedidos()
        db.add_all(vehiculos)
        db.add_all(pedidos)
        db.commit()
        print(f"Vehículos cargados: {len(vehiculos)} | Pedidos cargados: {len(pedidos)}")


if __name__ == "__main__":
    main()