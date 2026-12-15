"""Endpoints de optimización de rutas (RF-03) y consulta de planes."""
from datetime import date, datetime, time
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config as cfg
from app.database import get_db
from app.models import PlanRuta
from app.services.optimizacion import ErrorOptimizacion, generar_plan
from app.services.reporte import generar_pdf

router = APIRouter(prefix="/api", tags=["Optimización (RF-03)"])


class SolicitudOptimizacion(BaseModel):
    fecha: Optional[date] = Field(None, description="Fecha del reparto (por defecto, hoy)")
    hora_salida: time = Field(time(6, 0), description="Hora más temprana de salida del depósito")
    # RNF-01: la solución debe estar lista en 45 s como máximo; se limita a 40 s por seguridad
    tiempo_max_s: int = Field(cfg.OPT_TIEMPO_MAX_S, ge=3, le=40, description="Tiempo máximo de cálculo (s)")
    semilla: Optional[int] = Field(None, description="Semilla para resultados reproducibles")


class ResumenPlan(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    creado_en: datetime
    fecha: date
    tiempo_calculo_s: float
    distancia_total_km: float
    co2_kg: float
    costo_total: float


class PlanSalida(ResumenPlan):
    resultado: dict


@router.post("/optimizacion", response_model=PlanSalida, status_code=status.HTTP_201_CREATED)
def optimizar(solicitud: SolicitudOptimizacion, db: Session = Depends(get_db)):
    """Calcula el plan de rutas óptimo con el algoritmo genético y lo guarda."""
    fecha = solicitud.fecha or date.today()
    hora_salida_min = solicitud.hora_salida.hour * 60 + solicitud.hora_salida.minute
    try:
        return generar_plan(db, fecha, hora_salida_min, float(solicitud.tiempo_max_s), solicitud.semilla)
    except ErrorOptimizacion as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error))


@router.get("/planes", response_model=List[ResumenPlan])
def listar_planes(limit: int = Query(20, ge=1, le=100), db: Session = Depends(get_db)):
    """Últimos planes generados (sin el detalle de rutas, para ahorrar datos)."""
    consulta = select(PlanRuta).order_by(PlanRuta.id.desc()).limit(limit)
    return db.scalars(consulta).all()


@router.get("/planes/{plan_id}", response_model=PlanSalida)
def obtener_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(PlanRuta, plan_id)
    if plan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan no encontrado")
    return plan


@router.get("/planes/{plan_id}/reporte.pdf", response_class=Response)
def reporte_pdf(plan_id: int, db: Session = Depends(get_db)):
    """Reporte de sostenibilidad en PDF (RF-06) del plan indicado."""
    plan = db.get(PlanRuta, plan_id)
    if plan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan no encontrado")
    return Response(
        content=generar_pdf(plan),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="reporte-sostenibilidad-plan-{plan_id}.pdf"'},
    )