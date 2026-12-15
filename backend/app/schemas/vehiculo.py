"""Validación de entrada y salida de vehículos (OWASP: validar toda entrada)."""
import re
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

TipoVehiculo = Literal["camioneta", "furgon", "moto"]


class VehiculoEntrada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    placa: str = Field(..., description="Placa, ej. ABC-123")
    tipo: TipoVehiculo
    capacidad_kg: float = Field(..., gt=0, le=20000)
    consumo_km_l: float = Field(..., gt=0, le=60)
    # Si no se envía, se calcula: factor_diésel (kg CO2/L) / consumo (km/L)
    factor_emision_kg_km: Optional[float] = Field(None, gt=0, le=5)
    anio_fabricacion: int = Field(..., ge=1980)
    restriccion_centro_historico: bool = False
    activo: bool = True

    @field_validator("placa")
    @classmethod
    def validar_placa(cls, v: str) -> str:
        v = v.upper().replace(" ", "")
        if re.fullmatch(r"[A-Z0-9]{6}", v):
            v = f"{v[:3]}-{v[3:]}"
        if not re.fullmatch(r"[A-Z0-9]{3}-[A-Z0-9]{3}", v):
            raise ValueError("Placa inválida. Formato esperado: ABC-123")
        if not any(c.isdigit() for c in v):
            raise ValueError("La placa debe tener al menos un dígito (restricción vehicular)")
        return v

    @field_validator("anio_fabricacion")
    @classmethod
    def validar_anio(cls, v: int) -> int:
        if v > date.today().year + 1:
            raise ValueError("El año de fabricación no puede ser futuro")
        return v


class VehiculoSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    placa: str
    tipo: str
    capacidad_kg: float
    consumo_km_l: float
    factor_emision_kg_km: float
    anio_fabricacion: int
    restriccion_centro_historico: bool
    activo: bool
    ultimo_digito: Optional[int]
    mas_de_15_anios: bool