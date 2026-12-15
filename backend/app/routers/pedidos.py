"""Endpoints de gestión de pedidos (RF-02)."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Pedido
from app.schemas.pedido import EstadoEntrada, EstadoPedido, PedidoEntrada, PedidoSalida

router = APIRouter(prefix="/api/pedidos", tags=["Pedidos (RF-02)"])


def _buscar(db: Session, pedido_id: int) -> Pedido:
    pedido = db.get(Pedido, pedido_id)
    if pedido is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pedido no encontrado")
    return pedido


def _aplicar(pedido: Pedido, datos: PedidoEntrada) -> None:
    for campo, valor in datos.model_dump().items():
        setattr(pedido, campo, valor)


@router.get("", response_model=List[PedidoSalida])
def listar(
    estado: Optional[EstadoPedido] = None,
    limit: int = Query(200, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    """Lista pedidos con filtro por estado y paginación (Green Software)."""
    consulta = select(Pedido).order_by(Pedido.id).limit(limit).offset(offset)
    if estado is not None:
        consulta = consulta.where(Pedido.estado == estado)
    return db.scalars(consulta).all()


@router.get("/{pedido_id}", response_model=PedidoSalida)
def obtener(pedido_id: int, db: Session = Depends(get_db)):
    return _buscar(db, pedido_id)


@router.post("", response_model=PedidoSalida, status_code=status.HTTP_201_CREATED)
def crear(datos: PedidoEntrada, db: Session = Depends(get_db)):
    pedido = Pedido(estado="pendiente")
    _aplicar(pedido, datos)
    db.add(pedido)
    db.commit()
    db.refresh(pedido)
    return pedido


@router.put("/{pedido_id}", response_model=PedidoSalida)
def actualizar(pedido_id: int, datos: PedidoEntrada, db: Session = Depends(get_db)):
    pedido = _buscar(db, pedido_id)
    _aplicar(pedido, datos)
    db.commit()
    db.refresh(pedido)
    return pedido


@router.patch("/{pedido_id}/estado", response_model=PedidoSalida)
def cambiar_estado(pedido_id: int, datos: EstadoEntrada, db: Session = Depends(get_db)):
    """Cambia el estado (ej. 'entregado' desde el modo conductor)."""
    pedido = _buscar(db, pedido_id)
    pedido.estado = datos.estado
    db.commit()
    db.refresh(pedido)
    return pedido


@router.delete("/{pedido_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancelar(pedido_id: int, db: Session = Depends(get_db)):
    """Cancela el pedido (no lo borra, para conservar trazabilidad)."""
    pedido = _buscar(db, pedido_id)
    pedido.estado = "cancelado"
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)