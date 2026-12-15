"""Modelo PlanRuta: guarda cada plan optimizado.

Simplificación del MVP respecto al diseño (doc/02): las rutas y paradas se guardan como
JSON dentro del plan, junto con sus métricas principales en columnas para consultas rápidas.
"""
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PlanRuta(Base):
    __tablename__ = "plan_ruta"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    fecha: Mapped[date] = mapped_column(Date)
    tiempo_calculo_s: Mapped[float] = mapped_column(Float)
    distancia_total_km: Mapped[float] = mapped_column(Float)
    co2_kg: Mapped[float] = mapped_column(Float)
    costo_total: Mapped[float] = mapped_column(Float)
    resultado: Mapped[dict] = mapped_column(JSON)
