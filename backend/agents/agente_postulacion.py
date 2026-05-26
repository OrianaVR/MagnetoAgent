import json
from datetime import datetime
from ..models import Candidato, Vacante, Postulacion, LogTrazabilidad
from .agente_vacantes import calcular_match


def ejecutar_agente_postulacion(candidato: Candidato, db):
    vacantes = db.query(Vacante).all()

    postuladas = []
    omitidas   = []

    for v in vacantes:
        score = calcular_match(candidato, v)
        if score >= 75:
            existente = db.query(Postulacion).filter_by(
                candidato_id=candidato.id, vacante_id=v.id
            ).first()

            if not existente:
                p = Postulacion(
                    candidato_id=candidato.id,
                    vacante_id=v.id,
                    estado="enviada",
                    score_match=score,
                    fecha=datetime.utcnow(),
                )
                db.add(p)
                postuladas.append({"titulo": v.titulo, "empresa": v.empresa, "score": score})
            else:
                omitidas.append({
                    "titulo": v.titulo, "empresa": v.empresa,
                    "score": score, "razon": "Ya postulado anteriormente"
                })
        elif score >= 60:
            omitidas.append({
                "titulo": v.titulo, "empresa": v.empresa,
                "score": score, "razon": f"Match {score}% — por debajo del umbral de postulación (75%)"
            })

    db.commit()

    confianza = 88 if len(postuladas) >= 2 else 75 if len(postuladas) == 1 else 50

    if len(postuladas) >= 2:
        calidad = "Óptima"
        evaluacion = (
            f"Se postularon {len(postuladas)} vacante(s) con match superior al 75%. "
            f"El umbral de 75% garantiza que solo se envían postulaciones con alta probabilidad de avance. "
            f"Decisión sólida y bien justificada."
        )
    elif len(postuladas) == 1:
        calidad = "Aceptable"
        evaluacion = (
            "Solo se encontró 1 vacante apta para postular. "
            "Hay vacantes con match entre 60-74% que podrían considerarse si el candidato mejora su perfil. "
            "Se recomienda revisar las vacantes omitidas."
        )
    else:
        calidad = "Revisar"
        evaluacion = (
            "No se realizaron postulaciones nuevas. "
            "Puede ser porque ya estaban postuladas o porque el match es insuficiente. "
            "Revisar el perfil del candidato con el AgentePerfil."
        )

    motivo = (
        f"Se usó un umbral de match del 75% para garantizar calidad en las postulaciones. "
        f"De las vacantes evaluadas, {len(postuladas)} superaron el umbral y {len(omitidas)} fueron omitidas. "
        f"Las omisiones se deben a: match insuficiente o postulación previa existente."
    )

    entrada = {
        "candidato_id": candidato.id,
        "nombre": candidato.nombre,
        "umbral_minimo": 75,
    }

    salida = {
        "postuladas": postuladas,
        "omitidas": omitidas,
        "calidad": calidad,
    }

    log = LogTrazabilidad(
        candidato_id=candidato.id,
        agente="AgentePostulacion",
        accion="postular_vacantes",
        entrada_json=json.dumps(entrada, ensure_ascii=False),
        salida_json=json.dumps(salida, ensure_ascii=False),
        motivo=motivo,
        confianza=confianza,
        evaluacion=evaluacion,
        timestamp=datetime.utcnow(),
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    return {**salida, "log_id": log.id, "motivo": motivo, "evaluacion": evaluacion, "confianza": confianza}