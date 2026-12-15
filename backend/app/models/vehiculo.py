"""Modelo Vehículo (RF-01)."""
from datetime import date
from typing import Optional

from sqlalchemy import Boolean, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Vehiculo(Base):
    __tablename__ = "vehiculo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    placa: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    tipo: Mapped[str] = mapped_column(String(20))            # camioneta | furgon | moto
    capacidad_kg: Mapped[float] = mapped_column(Float)
    consumo_km_l: Mapped[float] = mapped_column(Float)
    factor_emision_kg_km: Mapped[float] = mapped_column(Float)
    anio_fabricacion: Mapped[int] = mapped_column(Integer)
    restriccion_centro_historico: Mapped[bool] = mapped_column(Boolean, default=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    @property
    def ultimo_digito(self) -> Optional[int]:
        """Último dígito numérico de la placa (restricción vehicular, RF-03)."""
        return next((int(c) for c in reversed(self.placa) if c.isdigit()), None)

    @property
    def mas_de_15_anios(self) -> bool:
        """Vehículos antiguos: alto factor de emisión (condición local de Lima)."""
        return self.anio_fabricacion <= date.today().year - 15