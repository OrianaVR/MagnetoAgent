from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Postulacion

router = APIRouter(prefix="/api/postulaciones", tags=["postulaciones"])


@router.get("/")
def listar_postulaciones(db: Session = Depends(get_db)):
    postulaciones = db.query(Postulacion).order_by(Postulacion.fecha.desc()).all()
    return [
        {
            "id": p.id,
            "candidato_id": p.candidato_id,
            "candidato_nombre": p.candidato.nombre if p.candidato else "—",
            "vacante_id": p.vacante_id,
            "vacante_titulo": p.vacante.titulo if p.vacante else "—",
            "empresa": p.vacante.empresa if p.vacante else "—",
            "estado": p.estado,
            "score_match": p.score_match,
            "fecha": p.fecha.strftime("%d/%m/%Y %H:%M") if p.fecha else "—",
        }
        for p in postulaciones
    ]


@router.get("/candidato/{candidato_id}")
def postulaciones_por_candidato(candidato_id: int, db: Session = Depends(get_db)):
    postulaciones = (
        db.query(Postulacion)
        .filter(Postulacion.candidato_id == candidato_id)
        .order_by(Postulacion.fecha.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "vacante_titulo": p.vacante.titulo if p.vacante else "—",
            "empresa": p.vacante.empresa if p.vacante else "—",
            "estado": p.estado,
            "score_match": p.score_match,
            "fecha": p.fecha.strftime("%d/%m/%Y %H:%M") if p.fecha else "—",
        }
        for p in postulaciones
    ]