"""Importa los modelos para que SQLAlchemy registre las tablas."""
from app.models.pedido import Pedido
from app.models.vehiculo import Vehiculo

__all__ = ["Pedido", "Vehiculo"]