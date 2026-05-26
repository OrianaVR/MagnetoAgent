"""
routers/candidatos.py — Repository Pattern + Observer Pattern
IMPORTANTE: /registro y /email/{email} deben estar ANTES de /{candidato_id}
para que FastAPI no los interprete como IDs.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.orm import Session

from ..database import get_db
from ..patterns import CandidatoRepository, EventBus, EVENTO_CANDIDATO_CREADO, EVENTO_CANDIDATO_UPDATED

router = APIRouter(prefix="/api/candidatos", tags=["candidatos"])


# ── Schemas ──────────────────────────────────────────────────

class RegistroRequest(BaseModel):
    nombre: str
    email: str
    habilidades: Optional[str] = ""
    anios_experiencia: Optional[int] = 0
    nivel_ingles: Optional[str] = "No especificado"
    expectativa_salarial: Optional[int] = 0
    cargo_deseado: Optional[str] = ""

class UpdateRequest(BaseModel):
    nombre: Optional[str] = None
    habilidades: Optional[str] = None
    anios_experiencia: Optional[int] = None
    nivel_ingles: Optional[str] = None
    expectativa_salarial: Optional[int] = None
    cargo_deseado: Optional[str] = None


# ── Endpoints (orden importa: rutas estáticas ANTES que /{id}) ──

@router.get("/")
def listar_candidatos(db: Session = Depends(get_db)):
    repo = CandidatoRepository(db)
    return [repo.serialize(c) for c in repo.find_all()]


@router.post("/registro")
def registrar_o_recuperar(body: RegistroRequest, db: Session = Depends(get_db)):
    """
    Crea el candidato en BD si no existe, o devuelve el existente por email.
    Llamado automáticamente al hacer login — garantiza que candidato_id sea real.
    """
    repo = CandidatoRepository(db)
    existente = repo.find_by_email(body.email)

    if existente:
        return {"creado": False, **repo.serialize(existente)}

    nuevo = repo.create(
        nombre=body.nombre,
        email=body.email,
        habilidades=body.habilidades or "",
        anios_experiencia=body.anios_experiencia or 0,
        nivel_ingles=body.nivel_ingles or "No especificado",
        expectativa_salarial=body.expectativa_salarial or 0,
        cargo_deseado=body.cargo_deseado or "",
    )

    EventBus.get().publish(EVENTO_CANDIDATO_CREADO, {
        "candidato_id": nuevo.id,
        "nombre": nuevo.nombre,
        "email": nuevo.email,
    })

    return {"creado": True, **repo.serialize(nuevo)}


@router.get("/{candidato_id}")
def obtener_candidato(candidato_id: int, db: Session = Depends(get_db)):
    repo = CandidatoRepository(db)
    c = repo.find_by_id(candidato_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidato no encontrado")
    return repo.serialize(c)


@router.put("/{candidato_id}")
def actualizar_candidato(candidato_id: int, body: UpdateRequest, db: Session = Depends(get_db)):
    repo = CandidatoRepository(db)
    c = repo.find_by_id(candidato_id)
    if not c:
        raise HTTPException(status_code=404, detail="Candidato no encontrado")

    actualizado = repo.update(c, body.dict(exclude_none=True))

    EventBus.get().publish(EVENTO_CANDIDATO_UPDATED, {
        "candidato_id": actualizado.id,
        "cambios": body.dict(exclude_none=True),
    })

    return repo.serialize(actualizado)
