"""Configuración central del backend: conexión a BD y parámetros del modelo.

Los valores del modelo están justificados en doc/01-analisis-requerimientos.md (sección 4).
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Carga backend/.env (nunca se sube a GitHub)
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("Falta DATABASE_URL en backend/.env")

# --- Costos (consigna: RF-06, RES-01) ---
PRECIO_DIESEL_GALON = 17.50          # S/ por galón
LITROS_POR_GALON = 3.785
PRECIO_DIESEL_LITRO = PRECIO_DIESEL_GALON / LITROS_POR_GALON
COSTO_MANTENIMIENTO_KM = 1.20        # S/ por km

# --- Emisiones (valores de referencia IPCC / GHG Protocol; base ISO 14083) ---
FACTOR_EMISION_DIESEL_KG_L = 2.68    # kg CO2 por litro de diésel
FACTOR_EMISION_GASOLINA_KG_L = 2.31  # kg CO2 por litro de gasolina
KG_CO2_POR_ARBOL_ANIO = 22.0         # supuesto de absorción por árbol

# --- Modelo de desplazamiento (supuestos documentados) ---
FACTOR_CORRECCION_DISTANCIA = 1.30   # haversine x 1.30 ~ red vial urbana
VELOCIDAD_BASE_KMH = 35.0
TIEMPO_SERVICIO_MIN = 10

# Depósito ficticio de DistriRápido en San Juan de Lurigancho
DEPOSITO = {"nombre": "Depósito DistriRápido (SJL)", "lat": -11.9890, "lon": -77.0070}

# Caja geográfica aproximada de Lima Metropolitana (validación de coordenadas)
LIMA_LAT_MIN, LIMA_LAT_MAX = -12.50, -11.70
LIMA_LON_MIN, LIMA_LON_MAX = -77.20, -76.70