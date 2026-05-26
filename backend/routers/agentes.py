from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Candidato
from ..agents.agente_perfil import ejecutar_agente_perfil
from ..agents.agente_vacantes import ejecutar_agente_vacantes
from ..agents.agente_postulacion import ejecutar_agente_postulacion
from ..agents.agente_seguimiento import ejecutar_agente_seguimiento

router = APIRouter(prefix="/api/agentes", tags=["agentes"])


def get_candidato_or_404(candidato_id: int, db: Session):
    candidato = db.query(Candidato).filter(Candidato.id == candidato_id).first()
    if not candidato:
        raise HTTPException(status_code=404, detail="Candidato no encontrado")
    return candidato


@router.post("/perfil/{candidato_id}")
def run_agente_perfil(candidato_id: int, db: Session = Depends(get_db)):
    candidato = get_candidato_or_404(candidato_id, db)
    return ejecutar_agente_perfil(candidato, db)


@router.post("/vacantes/{candidato_id}")
def run_agente_vacantes(candidato_id: int, db: Session = Depends(get_db)):
    candidato = get_candidato_or_404(candidato_id, db)
    return ejecutar_agente_vacantes(candidato, db)


@router.post("/postulacion/{candidato_id}")
def run_agente_postulacion(candidato_id: int, db: Session = Depends(get_db)):
    candidato = get_candidato_or_404(candidato_id, db)
    return ejecutar_agente_postulacion(candidato, db)


@router.post("/seguimiento/{candidato_id}")
def run_agente_seguimiento(candidato_id: int, db: Session = Depends(get_db)):
    candidato = get_candidato_or_404(candidato_id, db)
    return ejecutar_agente_seguimiento(candidato, db)