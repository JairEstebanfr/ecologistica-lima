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
# --- Motor de optimización (Fase 4) ---
OPT_TIEMPO_MAX_S = 30
OPT_POBLACION = 60
HORA_SALIDA_MIN = 6 * 60
HORA_CIERRE_MIN = 22 * 60
SUELDO_CONDUCTOR_MES = 1500.0
DIAS_LABORABLES_MES = 26
COSTO_FIJO_VEHICULO_DIA = SUELDO_CONDUCTOR_MES / DIAS_LABORABLES_MES
PRECIO_SOMBRA_CO2_KG = 0.15
PENALIDAD_TARDANZA_MIN = 1.5
PESO_PRIORIDAD = {"express": 3.0, "estandar": 1.0, "economico": 0.5}
PENALIDAD_EXCESO_KG = 25.0
PENALIDAD_EXCESO_TIEMPO_MIN = 5.0
PENALIDAD_CENTRO_HISTORICO = 500.0
TOLERANCIA_CORTE_MIN = 15
JORNADA_MAX_MIN = 8 * 60
CONDUCCION_CONTINUA_MAX_MIN = 4 * 60
DESCANSO_MIN = 60
FRANJAS_TRAFICO = [
    (5 * 60, 7 * 60, 1.0), (7 * 60, 9 * 60, 1.8), (9 * 60, 17 * 60, 1.2),
    (17 * 60, 20 * 60, 1.9), (20 * 60, 22 * 60, 1.0),
]
RESTRICCION_PLACA = {0: (1, 2), 1: (3, 4), 2: (5, 6), 3: (7, 8), 4: (9, 0)}
ZONAS_RIESGO = [
    {"nombre": "Ciudad Satélite (Santa Anita)", "lat": -12.0450, "lon": -76.9680, "radio_m": 700, "penalizacion": 20.0},
    {"nombre": "Laderas altas de SJL (cerros)", "lat": -11.9550, "lon": -76.9900, "radio_m": 900, "penalizacion": 20.0},
    {"nombre": "Zona industrial de Ate (nocturna)", "lat": -12.0300, "lon": -76.9350, "radio_m": 600, "penalizacion": 15.0},
]
CENTRO_HISTORICO = {"lat_min": -12.0700, "lat_max": -12.0400, "lon_min": -77.0550, "lon_max": -77.0200}



# --- Reporte de sostenibilidad (Fase 6, RF-06 / RES-01 / RES-02) ---
# Supuestos documentados: ver doc/01-analisis-requerimientos.md (sección de supuestos)
DIAS_LABORABLES_ANIO = DIAS_LABORABLES_MES * 12
DEPRECIACION_ANUAL = 0.20                      # RES-01: 20 % anual
VALOR_VEHICULO = {"camioneta": 60000.0, "furgon": 90000.0, "moto": 8000.0}   # S/ (supuesto de mercado)
SEGURO_ANUAL_PCT_VALOR = 0.04                  # SOAT + seguro vehicular ~ 4 % del valor al año (supuesto)
PRECIO_CREDITO_CARBONO_TON = 55.0              # S/ por tonelada de CO2 (~USD 15, mercado voluntario)
LINEA_BASE_CO2_TON_MES = 3.5                   # dato de la consigna: flota actual
META_CERO_NETO_ANIOS = 3                       # RES-02