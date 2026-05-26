from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

from .database import engine
from .models import Base
from .seed import seed_data
from .routers import agentes, candidatos, trazabilidad, postulaciones, orquestador
from .patterns import EventBus, EVENTO_CANDIDATO_CREADO, EVENTO_FLUJO_COMPLETADO

Base.metadata.create_all(bind=engine)
seed_data()

app = FastAPI(title="MagnetoAgent", version="3.0.0")

app.include_router(agentes.router)
app.include_router(candidatos.router)
app.include_router(trazabilidad.router)
app.include_router(postulaciones.router)
app.include_router(orquestador.router)

static_path = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_path), name="static")

# ── Listeners del EventBus (Observer Pattern) ──────────────
bus = EventBus.get()

def on_candidato_creado(payload):
    print(f"[Observer] Candidato creado: {payload['nombre']} <{payload['email']}>")

def on_flujo_completado(payload):
    print(f"[Observer] Flujo completado para candidato_id={payload['candidato_id']} pasos={payload['pasos']}")

bus.subscribe(EVENTO_CANDIDATO_CREADO,  on_candidato_creado)
bus.subscribe(EVENTO_FLUJO_COMPLETADO, on_flujo_completado)

# ── Rutas HTML ──────────────────────────────────────────────
@app.get("/")
def serve_login():
    return FileResponse(os.path.join(static_path, "login.html"))

@app.get("/dashboard")
def serve_dashboard():
    return FileResponse(os.path.join(static_path, "dashboard.html"))

@app.get("/perfil")
def serve_perfil():
    return FileResponse(os.path.join(static_path, "perfil_usuario.html"))

@app.get("/trazabilidad")
def serve_trazabilidad():
    return FileResponse(os.path.join(static_path, "trazabilidad.html"))
