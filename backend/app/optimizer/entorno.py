"""Entorno de Lima: distancias, tráfico simulado, restricción vehicular y zonas de riesgo.

Todo se calcula con parámetros de app/config.py (supuestos en doc/01, sección 4).
"""
from datetime import date
from typing import List, Optional, Sequence, Tuple

import numpy as np

from app import config as cfg

RADIO_TIERRA_KM = 6371.0088


def matriz_distancias(coords: Sequence[Tuple[float, float]]) -> np.ndarray:
    """Matriz de distancias en km: haversine x factor de corrección vial urbana."""
    lat = np.radians([c[0] for c in coords])
    lon = np.radians([c[1] for c in coords])
    dlat = lat[:, None] - lat[None, :]
    dlon = lon[:, None] - lon[None, :]
    a = np.sin(dlat / 2) ** 2 + np.cos(lat)[:, None] * np.cos(lat)[None, :] * np.sin(dlon / 2) ** 2
    return 2 * RADIO_TIERRA_KM * np.arcsin(np.sqrt(a)) * cfg.FACTOR_CORRECCION_DISTANCIA


def matriz_riesgo(coords: Sequence[Tuple[float, float]]) -> np.ndarray:
    """Penalidad (S/) por tramo cuyo punto medio cae dentro de una zona de riesgo (RES-10)."""
    lat = np.array([c[0] for c in coords])
    lon = np.array([c[1] for c in coords])
    medio_lat = (lat[:, None] + lat[None, :]) / 2
    medio_lon = (lon[:, None] + lon[None, :]) / 2
    riesgo = np.zeros_like(medio_lat)
    for z in cfg.ZONAS_RIESGO:
        dx = (medio_lon - z["lon"]) * np.cos(np.radians(z["lat"])) * 111.32
        dy = (medio_lat - z["lat"]) * 110.57
        dentro = np.sqrt(dx ** 2 + dy ** 2) * 1000 <= z["radio_m"]
        riesgo += dentro * z["penalizacion"]
    return riesgo


# ---------------- Tráfico simulado por franjas horarias ----------------
def factor_trafico(minuto: int) -> float:
    """Multiplicador del tiempo de viaje según la hora (minutos desde 00:00)."""
    for inicio, fin, factor in cfg.FRANJAS_TRAFICO:
        if inicio <= minuto < fin:
            return factor
    return 1.0


def tabla_factores() -> List[float]:
    """Factor de tráfico precalculado para cada minuto del día."""
    return [factor_trafico(m) for m in range(1440)]


def nivel_trafico(factor: float) -> str:
    """Semáforo de congestión para el mapa (RF-04)."""
    if factor >= 1.7:
        return "rojo"
    if factor >= 1.15:
        return "amarillo"
    return "verde"


# ---------------- Restricciones normativas ----------------
def ultimo_digito(placa: str) -> Optional[int]:
    return next((int(c) for c in reversed(placa) if c.isdigit()), None)


def puede_circular(placa: str, fecha: date) -> bool:
    """Restricción vehicular por último dígito de la placa (tabla configurable)."""
    digitos_restringidos = cfg.RESTRICCION_PLACA.get(fecha.weekday(), ())
    return ultimo_digito(placa) not in digitos_restringidos


def en_centro_historico(lat: float, lon: float) -> bool:
    c = cfg.CENTRO_HISTORICO
    return c["lat_min"] <= lat <= c["lat_max"] and c["lon_min"] <= lon <= c["lon_max"]


def hhmm(minutos: float) -> str:
    """Convierte minutos desde 00:00 a 'HH:MM'."""
    m = int(round(minutos))
    return f"{(m // 60) % 24:02d}:{m % 60:02d}"
