import json
from datetime import datetime, timedelta
from ..models import Candidato, Postulacion, LogTrazabilidad


def ejecutar_agente_seguimiento(candidato: Candidato, db):
    postulaciones = db.query(Postulacion).filter_by(candidato_id=candidato.id).all()

    alertas      = []
    al_dia       = []
    recomendaciones = []

    ahora = datetime.utcnow()

    for p in postulaciones:
        dias = (ahora - p.fecha).days
        vacante = p.vacante

        if p.estado == "enviada":
            if dias >= 5:
                alertas.append({
                    "vacante": vacante.titulo,
                    "empresa": vacante.empresa,
                    "dias_sin_respuesta": dias,
                    "alerta": f"Sin respuesta hace {dias} días — contactar a {vacante.empresa} hoy",
                    "urgencia": "alta" if dias >= 7 else "media",
                })
                recomendaciones.append(
                    f"Hacer seguimiento directo a {vacante.empresa} para '{vacante.titulo}'."
                )
            elif dias >= 2:
                al_dia.append({
                    "vacante": vacante.titulo,
                    "empresa": vacante.empresa,
                    "dias": dias,
                    "estado": "En revisión — tiempo normal",
                })
            else:
                al_dia.append({
                    "vacante": vacante.titulo,
                    "empresa": vacante.empresa,
                    "dias": dias,
                    "estado": "Recién enviada — esperar respuesta",
                })

    if not recomendaciones and postulaciones:
        recomendaciones.append("Todas las postulaciones están dentro del tiempo esperado de respuesta.")

    if not postulaciones:
        recomendaciones.append("El candidato no tiene postulaciones activas. Ejecutar AgentePostulacion primero.")

    confianza = 90 if not alertas else 60 if len(alertas) == 1 else 50

    if not alertas:
        calidad = "Óptima"
        evaluacion = (
            "Todas las postulaciones están dentro del tiempo esperado. "
            "No se requiere intervención del reclutador en este momento."
        )
    elif len(alertas) == 1:
        calidad = "Aceptable"
        evaluacion = (
            f"Hay {len(alertas)} postulación que requiere seguimiento. "
            "La confianza es moderada porque no se tienen datos históricos completos de los tiempos de respuesta de esta empresa. "
            "Se recomienda que el reclutador confirme antes de contactar."
        )
    else:
        calidad = "Revisar"
        evaluacion = (
            f"Hay {len(alertas)} postulaciones sin respuesta fuera del tiempo normal. "
            "Intervención humana recomendada. El agente no puede determinar si el silencio es rechazo implícito o demora."
        )

    motivo = (
        f"Se revisaron {len(postulaciones)} postulación(es) activa(s) de {candidato.nombre}. "
        f"Criterio de alerta: más de 5 días sin respuesta. "
        f"Se encontraron {len(alertas)} alerta(s) y {len(al_dia)} postulación(es) en seguimiento normal."
    )

    entrada = {
        "candidato_id": candidato.id,
        "nombre": candidato.nombre,
        "postulaciones_activas": len(postulaciones),
        "criterio_alerta_dias": 5,
    }

    salida = {
        "alertas": alertas,
        "al_dia": al_dia,
        "recomendaciones": recomendaciones,
        "calidad": calidad,
    }

    log = LogTrazabilidad(
        candidato_id=candidato.id,
        agente="AgenteSeguimiento",
        accion="revisar_postulaciones",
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