"""
routers/trazabilidad.py
Usa LogRepository (Repository Pattern) para acceso a logs.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..patterns import LogRepository

router = APIRouter(prefix="/api/trazabilidad", tags=["trazabilidad"])


@router.get("/")
def obtener_logs(db: Session = Depends(get_db)):
    repo = LogRepository(db)
    return [repo.serialize(l) for l in repo.find_all()]


@router.get("/candidato/{candidato_id}")
def logs_por_candidato(candidato_id: int, db: Session = Depends(get_db)):
    repo = LogRepository(db)
    return [repo.serialize(l) for l in repo.find_by_candidato(candidato_id)]


@router.get("/stats")
def stats_trazabilidad(db: Session = Depends(get_db)):
    return LogRepository(db).stats()
