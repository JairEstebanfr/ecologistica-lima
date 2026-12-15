"""Punto de entrada de la API EcoLogística Lima (FastAPI)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import models  # noqa: F401  (registra las tablas en Base)
from app.database import Base, engine
from app.routers import optimizacion, pedidos, vehiculos, zonas


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crea las tablas al iniciar (para el MVP; en producción se usaría Alembic)."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="EcoLogística Lima API",
    description="Optimizador de rutas sostenibles (VRPTW / Green VRP) para DistriRápido S.A.C.",
    version="0.3.0",
    lifespan=lifespan,
)

# CORS: solo el frontend local (OWASP: no abrir a "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)

app.include_router(vehiculos.router)
app.include_router(pedidos.router)
app.include_router(optimizacion.router)
app.include_router(zonas.router)


@app.get("/api/salud", tags=["Sistema"])
def salud() -> dict:
    """Verifica que el servicio esté activo."""
    return {"estado": "ok", "servicio": "EcoLogística Lima"}