"""Punto de entrada de la API EcoLogística Lima (FastAPI)."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="EcoLogística Lima API",
    description="Optimizador de rutas sostenibles (VRPTW / Green VRP) para DistriRápido S.A.C.",
    version="0.1.0",
)

# CORS: solo permitimos el frontend local (OWASP: no abrir a "*")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


@app.get("/api/salud", tags=["Sistema"])
def salud() -> dict:
    """Verifica que el servicio esté activo."""
    return {"estado": "ok", "servicio": "EcoLogística Lima"}# Pega aquí el contenido de main.py
