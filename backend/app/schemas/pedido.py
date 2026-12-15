"""Validación de entrada y salida de pedidos."""
from datetime import time
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.config import LIMA_LAT_MAX, LIMA_LAT_MIN, LIMA_LON_MAX, LIMA_LON_MIN

Prioridad = Literal["express", "estandar", "economico"]
TipoProducto = Literal["perecedero", "no_perecedero"]
EstadoPedido = Literal["pendiente", "asignado", "entregado", "cancelado"]


class PedidoEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    cliente_id: str = Field(..., min_length=1, max_length=30)
    direccion: str = Field(..., min_length=3, max_length=200)
    # Punto de referencia para direcciones sin nomenclatura estándar (SJL)
    referencia: Optional[str] = Field(None, max_length=200)
    lat: float
    lon: float
    peso_kg: float = Field(..., gt=0, le=5000)
    volumen_m3: float = Field(..., gt=0, le=50)
    ventana_inicio: time
    ventana_fin: time
    prioridad: Prioridad = "estandar"
    tipo_producto: TipoProducto = "no_perecedero"

    @field_validator("lat")
    @classmethod
    def validar_lat(cls, v: float) -> float:
        if not LIMA_LAT_MIN <= v <= LIMA_LAT_MAX:
            raise ValueError("La latitud está fuera de Lima Metropolitana")
        return v

    @field_validator("lon")
    @classmethod
    def validar_lon(cls, v: float) -> float:
        if not LIMA_LON_MIN <= v <= LIMA_LON_MAX:
            raise ValueError("La longitud está fuera de Lima Metropolitana")
        return v

    @model_validator(mode="after")
    def validar_ventana(self):
        if self.ventana_fin <= self.ventana_inicio:
            raise ValueError("La ventana de fin debe ser posterior a la de inicio")
        return self


class EstadoEntrada(BaseModel):
    estado: EstadoPedido


class PedidoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: str
    direccion: str
    referencia: Optional[str]
    lat: float
    lon: float
    peso_kg: float
    volumen_m3: float
    ventana_inicio: time
    ventana_fin: time
    prioridad: str
    tipo_producto: str
    estado: str