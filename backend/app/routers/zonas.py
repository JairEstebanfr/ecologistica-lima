"""Zonas sensibles para el mapa (RF-04, RES-10): zonas de riesgo, centro histórico y depósito."""
from fastapi import APIRouter

from app import config as cfg

router = APIRouter(prefix="/api", tags=["Mapa (RF-04)"])


@router.get("/zonas-riesgo")
def zonas_riesgo() -> dict:
    """Devuelve los datos geográficos fijos que el mapa dibuja encima de las rutas."""
    return {
        "zonas": cfg.ZONAS_RIESGO,
        "centro_historico": cfg.CENTRO_HISTORICO,
        "deposito": cfg.DEPOSITO,
    }