"""Modelo Pedido (RF-02)."""
from datetime import time as dtime
from typing import Optional

from sqlalchemy import Float, Integer, String, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Pedido(Base):
    __tablename__ = "pedido"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[str] = mapped_column(String(30))
    direccion: Mapped[str] = mapped_column(String(200))
    referencia: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    lat: Mapped[float] = mapped_column(Float)
    lon: Mapped[float] = mapped_column(Float)
    peso_kg: Mapped[float] = mapped_column(Float)
    volumen_m3: Mapped[float] = mapped_column(Float)
    ventana_inicio: Mapped[dtime] = mapped_column(Time)
    ventana_fin: Mapped[dtime] = mapped_column(Time)
    prioridad: Mapped[str] = mapped_column(String(15), default="estandar")
    tipo_producto: Mapped[str] = mapped_column(String(20), default="no_perecedero")
    # pendiente | asignado | entregado | cancelado
    estado: Mapped[str] = mapped_column(String(15), default="pendiente", index=True)