import json
from datetime import datetime
from ..models import Candidato, Vacante, LogTrazabilidad


def calcular_match(candidato: Candidato, vacante: Vacante) -> float:
    score = 0
    habilidades_c = [h.strip().lower() for h in candidato.habilidades.split(",")]
    requisitos_v  = [r.strip().lower() for r in vacante.requisitos.split(",")]

    coincidencias = sum(1 for r in requisitos_v if any(r in h or h in r for h in habilidades_c))
    total = len(requisitos_v)
    if total > 0:
        score += (coincidencias / total) * 60

    if candidato.expectativa_salarial > 0:
        if vacante.salario_min <= candidato.expectativa_salarial <= vacante.salario_max:
            score += 20
        elif candidato.expectativa_salarial < vacante.salario_min:
            score += 10

    req_lower = vacante.requisitos.lower()
    if "inglés" in req_lower or "ingles" in req_lower:
        niveles = ["b1", "b2", "c1", "c2"]
        nivel_c = candidato.nivel_ingles.lower()
        if any(n in nivel_c for n in niveles):
            score += 20
    else:
        score += 20

    return round(min(score, 100), 1)


def ejecutar_agente_vacantes(candidato: Candidato, db):
    vacantes = db.query(Vacante).all()

    resultados = []
    descartadas = []

    for v in vacantes:
        match = calcular_match(candidato, v)
        if match >= 60:
            resultados.append({"vacante": v, "score": match})
        else:
            descartadas.append({"titulo": v.titulo, "empresa": v.empresa, "score": match})

    resultados.sort(key=lambda x: x["score"], reverse=True)

    confianza = 90 if len(resultados) >= 3 else 70 if len(resultados) >= 1 else 50

    if len(resultados) >= 3:
        calidad = "Óptima"
        evaluacion = (
            f"Se encontraron {len(resultados)} vacantes con match superior al 60%. "
            f"El algoritmo de matching basado en habilidades y salario es confiable para este perfil. "
            f"Se recomienda priorizar las top 3."
        )
    elif len(resultados) >= 1:
        calidad = "Aceptable"
        evaluacion = (
            f"Solo {len(resultados)} vacante(s) con match aceptable. "
            f"El perfil del candidato es específico. "
            f"Considerar ampliar búsqueda o mejorar el perfil primero."
        )
    else:
        calidad = "Revisar"
        evaluacion = (
            "No se encontraron vacantes con match suficiente. "
            "El perfil necesita ser completado antes de continuar. "
            "Verificar si las habilidades del candidato están bien registradas."
        )

    motivo = (
        f"Se evaluaron {len(vacantes)} vacantes activas contra el perfil de {candidato.nombre}. "
        f"Criterios usados: coincidencia de habilidades (60%), rango salarial (20%), nivel de inglés (20%). "
        f"Se descartaron {len(descartadas)} vacantes por score menor al 60%."
    )

    entrada = {
        "candidato_id": candidato.id,
        "habilidades": candidato.habilidades,
        "expectativa_salarial": candidato.expectativa_salarial,
        "nivel_ingles": candidato.nivel_ingles,
        "vacantes_evaluadas": len(vacantes),
    }

    salida = {
        "matches": [{"id": r["vacante"].id, "titulo": r["vacante"].titulo, "empresa": r["vacante"].empresa, "score": r["score"]} for r in resultados],
        "descartadas": descartadas,
        "calidad": calidad,
    }

    log = LogTrazabilidad(
        candidato_id=candidato.id,
        agente="AgenteVacantes",
        accion="buscar_vacantes",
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