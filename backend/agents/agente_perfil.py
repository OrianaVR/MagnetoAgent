import json
from datetime import datetime
from ..models import Candidato, LogTrazabilidad


def ejecutar_agente_perfil(candidato: Candidato, db):

    habilidades = [h.strip().lower() for h in candidato.habilidades.split(",")]
    score = 50
    gaps = []

    if candidato.anios_experiencia >= 3:
        score += 15
    elif candidato.anios_experiencia >= 1:
        score += 8

    if candidato.nivel_ingles in ["B2", "C1", "C2"]:
        score += 15
    else:
        gaps.append("inglés B2 o superior")

    if len(habilidades) >= 4:
        score += 10

    palabras_blandas = ["liderazgo", "comunicación", "trabajo en equipo", "gestión"]
    tiene_blandas = any(p in candidato.habilidades.lower() for p in palabras_blandas)
    if not tiene_blandas:
        gaps.append("habilidades blandas documentadas")
        score -= 5

    if candidato.cargo_deseado:
        score += 5

    score = max(0, min(100, score))

    confianza = 85 if len(gaps) == 0 else 70 if len(gaps) == 1 else 60

    if score >= 80:
        calidad = "Óptima"
        evaluacion = (
            f"Perfil sólido con score de {score}/100. "
            f"El candidato cumple la mayoría de requisitos del mercado actual. "
            f"Apto para postular sin ajustes previos."
        )
    elif score >= 60:
        calidad = "Aceptable"
        evaluacion = (
            f"Perfil aceptable con score de {score}/100. "
            f"Tiene base técnica pero gaps que reducen el match con algunas vacantes. "
            f"Se recomienda pedir al candidato que complete su perfil antes de postular masivamente."
        )
    else:
        calidad = "Revisar"
        evaluacion = (
            f"Perfil incompleto con score de {score}/100. "
            f"Los gaps detectados impactan directamente el matching. "
            f"Se recomienda no postular hasta completar el perfil."
        )

    motivo = (
        f"El candidato tiene {candidato.anios_experiencia} año(s) de experiencia "
        f"y domina: {candidato.habilidades}. "
        f"Nivel de inglés: {candidato.nivel_ingles}. "
        f"{'No se detectaron gaps críticos.' if not gaps else 'Gaps detectados: ' + ', '.join(gaps) + '.'}"
    )

    entrada = {
        "candidato_id": candidato.id,
        "nombre": candidato.nombre,
        "habilidades": candidato.habilidades,
        "anios_experiencia": candidato.anios_experiencia,
        "nivel_ingles": candidato.nivel_ingles,
    }

    salida = {
        "score": score,
        "gaps": gaps,
        "habilidades_detectadas": habilidades,
        "calidad": calidad,
    }

    log = LogTrazabilidad(
        candidato_id=candidato.id,
        agente="AgentePerfil",
        accion="analizar_cv",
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