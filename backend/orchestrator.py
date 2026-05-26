"""
orchestrator.py — Orquestador LangGraph
Refactorizado con 4 patrones de diseño:
  - Factory Method: AgenteFactory crea agentes sin acoplar clases
  - Strategy: ScoringContext elige la estrategia de scoring
  - Repository: LogRepository para guardar trazabilidad
  - Observer: EventBus publica eventos de cada nodo

Flujo: START → AgentePerfil → AgenteVacantes → AgentePostulacion → AgenteSeguimiento → END
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional, TypedDict

from .models import Candidato
from .patterns import (
    AgenteFactory, ScoringContext,
    LogRepository, CandidatoRepository,
    EventBus, EVENTO_LOG_REGISTRADO, EVENTO_FLUJO_COMPLETADO,
)


# ── Estado compartido del grafo ──────────────────────────────

class EstadoOrquestador(TypedDict):
    candidato_id:          int
    candidato_nombre:      str
    resultado_perfil:      Optional[Dict]
    resultado_vacantes:    Optional[Dict]
    resultado_postulacion: Optional[Dict]
    resultado_seguimiento: Optional[Dict]
    debe_continuar:        bool
    hay_matches:           bool
    pasos_ejecutados:      List[str]
    errores:               List[str]
    inicio:                str


# ── Helpers ──────────────────────────────────────────────────

def _registrar(estado: EstadoOrquestador, log_repo: LogRepository,
                paso: str, entrada: Dict, salida: Dict,
                motivo: str, confianza: float):
    """Registra un paso del orquestador usando Repository Pattern."""
    log = log_repo.create(
        candidato_id=estado["candidato_id"],
        agente="Orquestador-LangGraph",
        accion=paso,
        entrada_json=json.dumps(entrada, ensure_ascii=False),
        salida_json=json.dumps(salida, ensure_ascii=False),
        motivo=motivo,
        confianza=confianza,
        evaluacion=f"Paso '{paso}' ejecutado por el orquestador LangGraph.",
    )
    # Observer: notifica que se registró un log
    EventBus.get().publish(EVENTO_LOG_REGISTRADO, {
        "log_id": log.id,
        "paso": paso,
        "candidato_id": estado["candidato_id"],
    })


# ── Nodos del grafo ──────────────────────────────────────────

def nodo_analizar_perfil(estado: EstadoOrquestador, db, candidato: Candidato,
                          log_repo: LogRepository) -> EstadoOrquestador:
    # Factory: crea el agente sin conocer la clase concreta
    agente = AgenteFactory.crear("perfil")
    resultado = agente.ejecutar(candidato, db)

    # Strategy: elige estrategia de scoring según el perfil del candidato
    ctx = ScoringContext.para_candidato(candidato)
    scoring = ctx.ejecutar(candidato)
    score = scoring["score"]
    debe_continuar = score >= 40

    _registrar(estado, log_repo, "decision_tras_perfil",
        entrada={"candidato_id": estado["candidato_id"], "estrategia_scoring": scoring["estrategia_usada"]},
        salida={"score": score, "decision": "continuar" if debe_continuar else "detener",
                "gaps": scoring["gaps"], "log_agente_id": resultado.get("log_id")},
        motivo=f"Score {score}/100 {'≥' if debe_continuar else '<'} 40 — {'apto' if debe_continuar else 'no apto'} para matching.",
        confianza=resultado.get("confianza", 70),
    )
    return {**estado,
            "resultado_perfil": {**resultado, "score": score, "gaps": scoring["gaps"]},
            "debe_continuar": debe_continuar,
            "pasos_ejecutados": estado["pasos_ejecutados"] + ["analizar_perfil"]}


def nodo_buscar_vacantes(estado: EstadoOrquestador, db, candidato: Candidato,
                          log_repo: LogRepository) -> EstadoOrquestador:
    agente = AgenteFactory.crear("vacantes")
    resultado = agente.ejecutar(candidato, db)
    matches = resultado.get("matches", [])
    hay_matches = len(matches) > 0

    _registrar(estado, log_repo, "decision_tras_vacantes",
        entrada={"score_perfil": estado["resultado_perfil"]["score"]},
        salida={"vacantes_con_match": len(matches),
                "decision": "continuar" if hay_matches else "detener",
                "top_matches": matches[:3]},
        motivo=f"Se encontraron {len(matches)} vacante(s) compatibles.",
        confianza=resultado.get("confianza", 70),
    )
    return {**estado, "resultado_vacantes": resultado, "hay_matches": hay_matches,
            "pasos_ejecutados": estado["pasos_ejecutados"] + ["buscar_vacantes"]}


def nodo_postular(estado: EstadoOrquestador, db, candidato: Candidato,
                  log_repo: LogRepository) -> EstadoOrquestador:
    agente = AgenteFactory.crear("postulacion")
    resultado = agente.ejecutar(candidato, db)
    postuladas = resultado.get("postuladas", [])

    _registrar(estado, log_repo, "decision_tras_postulacion",
        entrada={"vacantes_candidatas": len(estado["resultado_vacantes"].get("matches", []))},
        salida={"postulaciones_realizadas": len(postuladas),
                "postulaciones_omitidas": len(resultado.get("omitidas", []))},
        motivo=f"Se realizaron {len(postuladas)} postulación(es) automáticas con match ≥ 75%.",
        confianza=resultado.get("confianza", 75),
    )
    return {**estado, "resultado_postulacion": resultado,
            "pasos_ejecutados": estado["pasos_ejecutados"] + ["postular"]}


def nodo_seguimiento(estado: EstadoOrquestador, db, candidato: Candidato,
                     log_repo: LogRepository) -> EstadoOrquestador:
    agente = AgenteFactory.crear("seguimiento")
    resultado = agente.ejecutar(candidato, db)
    alertas = resultado.get("alertas", [])

    _registrar(estado, log_repo, "flujo_completado",
        entrada={"postulaciones_nuevas": len(estado.get("resultado_postulacion", {}).get("postuladas", []))},
        salida={"alertas_generadas": len(alertas), "flujo_completado": True,
                "pasos_totales": len(estado["pasos_ejecutados"]) + 1},
        motivo="El orquestador completó el flujo de 4 agentes exitosamente.",
        confianza=resultado.get("confianza", 80),
    )
    return {**estado, "resultado_seguimiento": resultado,
            "pasos_ejecutados": estado["pasos_ejecutados"] + ["seguimiento"]}


def nodo_detener(estado: EstadoOrquestador, log_repo: LogRepository,
                 motivo_parada: str) -> EstadoOrquestador:
    _registrar(estado, log_repo, "flujo_detenido",
        entrada={"pasos_ejecutados": estado["pasos_ejecutados"]},
        salida={"motivo_parada": motivo_parada, "flujo_completado": False},
        motivo=motivo_parada, confianza=100,
    )
    return {**estado, "pasos_ejecutados": estado["pasos_ejecutados"] + ["detenido"]}


# ── Función principal ────────────────────────────────────────

def ejecutar_flujo_completo(candidato: Candidato, db) -> Dict[str, Any]:
    inicio = datetime.utcnow()
    log_repo = LogRepository(db)  # Repository Pattern

    estado: EstadoOrquestador = {
        "candidato_id":          candidato.id,
        "candidato_nombre":      candidato.nombre,
        "resultado_perfil":      None,
        "resultado_vacantes":    None,
        "resultado_postulacion": None,
        "resultado_seguimiento": None,
        "debe_continuar":        True,
        "hay_matches":           False,
        "pasos_ejecutados":      [],
        "errores":               [],
        "inicio":                inicio.isoformat(),
    }

    _registrar(estado, log_repo, "inicio_flujo",
        entrada={"candidato_id": candidato.id, "nombre": candidato.nombre,
                 "habilidades": candidato.habilidades, "experiencia": candidato.anios_experiencia,
                 "agentes_factory": AgenteFactory.tipos_disponibles()},
        salida={"estado": "iniciado"},
        motivo="El orquestador LangGraph inició el flujo automático.",
        confianza=100,
    )

    try:
        estado = nodo_analizar_perfil(estado, db, candidato, log_repo)
    except Exception as e:
        estado["errores"].append(f"analizar_perfil: {e}")
        return _resumen(estado, inicio)

    if not estado["debe_continuar"]:
        estado = nodo_detener(estado, log_repo,
            f"Score {estado['resultado_perfil']['score']}/100 < 40. Perfil insuficiente.")
        return _resumen(estado, inicio)

    try:
        estado = nodo_buscar_vacantes(estado, db, candidato, log_repo)
    except Exception as e:
        estado["errores"].append(f"buscar_vacantes: {e}")
        return _resumen(estado, inicio)

    if not estado["hay_matches"]:
        estado = nodo_detener(estado, log_repo,
            "Sin vacantes con match ≥ 60%. Ampliar habilidades o ajustar expectativa salarial.")
        return _resumen(estado, inicio)

    try:
        estado = nodo_postular(estado, db, candidato, log_repo)
    except Exception as e:
        estado["errores"].append(f"postular: {e}")
        return _resumen(estado, inicio)

    try:
        estado = nodo_seguimiento(estado, db, candidato, log_repo)
    except Exception as e:
        estado["errores"].append(f"seguimiento: {e}")

    return _resumen(estado, inicio)


def _resumen(estado: EstadoOrquestador, inicio: datetime) -> Dict[str, Any]:
    duracion_ms = int((datetime.utcnow() - inicio).total_seconds() * 1000)
    return {
        "candidato_id":      estado["candidato_id"],
        "candidato_nombre":  estado["candidato_nombre"],
        "pasos_ejecutados":  estado["pasos_ejecutados"],
        "flujo_completo":    "detenido" not in estado["pasos_ejecutados"],
        "duracion_ms":       duracion_ms,
        "errores":           estado["errores"],
        "perfil":            estado.get("resultado_perfil"),
        "vacantes":          estado.get("resultado_vacantes"),
        "postulacion":       estado.get("resultado_postulacion"),
        "seguimiento":       estado.get("resultado_seguimiento"),
        "resumen": {
            "score_perfil":         (estado.get("resultado_perfil") or {}).get("score", 0),
            "vacantes_compatibles": len((estado.get("resultado_vacantes") or {}).get("matches", [])),
            "postulaciones_nuevas": len((estado.get("resultado_postulacion") or {}).get("postuladas", [])),
            "alertas_seguimiento":  len((estado.get("resultado_seguimiento") or {}).get("alertas", [])),
        },
    }
