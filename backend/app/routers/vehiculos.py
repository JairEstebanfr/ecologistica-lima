"""Endpoints de gestión de flota (RF-01)."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import FACTOR_EMISION_DIESEL_KG_L
from app.database import get_db
from app.models import Vehiculo
from app.schemas.vehiculo import VehiculoEntrada, VehiculoSalida

router = APIRouter(prefix="/api/vehiculos", tags=["Flota (RF-01)"])


def _buscar(db: Session, vehiculo_id: int) -> Vehiculo:
    vehiculo = db.get(Vehiculo, vehiculo_id)
    if vehiculo is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehículo no encontrado")
    return vehiculo


def _validar_placa_unica(db: Session, placa: str, excluir_id: int | None = None) -> None:
    consulta = select(Vehiculo.id).where(Vehiculo.placa == placa)
    if excluir_id is not None:
        consulta = consulta.where(Vehiculo.id != excluir_id)
    if db.scalar(consulta) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Ya existe un vehículo con la placa {placa} (puede estar dado de baja)",
        )


def _aplicar(vehiculo: Vehiculo, datos: VehiculoEntrada) -> None:
    """Copia los datos validados al modelo; calcula el factor de emisión si falta."""
    vehiculo.placa = datos.placa
    vehiculo.tipo = datos.tipo
    vehiculo.capacidad_kg = datos.capacidad_kg
    vehiculo.consumo_km_l = datos.consumo_km_l
    vehiculo.factor_emision_kg_km = (
        datos.factor_emision_kg_km
        if datos.factor_emision_kg_km is not None
        else round(FACTOR_EMISION_DIESEL_KG_L / datos.consumo_km_l, 4)
    )
    vehiculo.anio_fabricacion = datos.anio_fabricacion
    vehiculo.restriccion_centro_historico = datos.restriccion_centro_historico
    vehiculo.activo = datos.activo


@router.get("", response_model=List[VehiculoSalida])
def listar(
    incluir_inactivos: bool = False,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Lista vehículos (por defecto solo los activos), con paginación."""
    consulta = select(Vehiculo).order_by(Vehiculo.id).limit(limit).offset(offset)
    if not incluir_inactivos:
        consulta = consulta.where(Vehiculo.activo.is_(True))
    return db.scalars(consulta).all()


@router.get("/{vehiculo_id}", response_model=VehiculoSalida)
def obtener(vehiculo_id: int, db: Session = Depends(get_db)):
    return _buscar(db, vehiculo_id)


@router.post("", response_model=VehiculoSalida, status_code=status.HTTP_201_CREATED)
def crear(datos: VehiculoEntrada, db: Session = Depends(get_db)):
    _validar_placa_unica(db, datos.placa)
    vehiculo = Vehiculo()
    _aplicar(vehiculo, datos)
    db.add(vehiculo)
    db.commit()
    db.refresh(vehiculo)
    return vehiculo


@router.put("/{vehiculo_id}", response_model=VehiculoSalida)
def actualizar(vehiculo_id: int, datos: VehiculoEntrada, db: Session = Depends(get_db)):
    vehiculo = _buscar(db, vehiculo_id)
    _validar_placa_unica(db, datos.placa, excluir_id=vehiculo_id)
    _aplicar(vehiculo, datos)
    db.commit()
    db.refresh(vehiculo)
    return vehiculo


@router.delete("/{vehiculo_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar(vehiculo_id: int, db: Session = Depends(get_db)):
    """Baja lógica: conserva el historial de rutas que usaron el vehículo."""
    vehiculo = _buscar(db, vehiculo_id)
    vehiculo.activo = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)