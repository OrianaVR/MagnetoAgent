"""
routers/orquestador.py
POST /api/orquestador/{candidato_id}   — flujo normal por ID
POST /api/orquestador/por-email        — flujo para candidato nuevo (sin ID previo)
Usa Factory Pattern para crear agentes y Repository para candidatos.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..patterns import CandidatoRepository, EventBus, EVENTO_FLUJO_COMPLETADO
from ..orchestrator import ejecutar_flujo_completo

router = APIRouter(prefix="/api/orquestador", tags=["orquestador"])


class FlujoPorEmailRequest(BaseModel):
    email: str
    nombre: str


@router.post("/{candidato_id}")
def run_flujo_por_id(candidato_id: int, db: Session = Depends(get_db)):
    repo = CandidatoRepository(db)
    candidato = repo.find_by_id(candidato_id)
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato no encontrado")

    resultado = ejecutar_flujo_completo(candidato, db)

    EventBus.get().publish(EVENTO_FLUJO_COMPLETADO, {
        "candidato_id": candidato_id,
        "pasos": resultado.get("pasos_ejecutados", []),
    })
    return resultado


@router.post("/por-email/run")
def run_flujo_por_email(body: FlujoPorEmailRequest, db: Session = Depends(get_db)):
    """
    Permite ejecutar el flujo para un candidato buscando por email.
    Si el candidato no existe todavía, lo crea con datos mínimos.
    """
    repo = CandidatoRepository(db)
    candidato = repo.find_by_email(body.email)

    if not candidato:
        candidato = repo.create(
            nombre=body.nombre,
            email=body.email,
            habilidades="",
            anios_experiencia=0,
            nivel_ingles="No especificado",
            expectativa_salarial=0,
            cargo_deseado="",
        )

    resultado = ejecutar_flujo_completo(candidato, db)

    EventBus.get().publish(EVENTO_FLUJO_COMPLETADO, {
        "candidato_id": candidato.id,
        "pasos": resultado.get("pasos_ejecutados", []),
    })
    return {**resultado, "candidato_id_real": candidato.id}
