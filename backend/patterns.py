"""
patterns.py — Patrones de diseño implementados
================================================

PATRÓN 1 — REPOSITORY PATTERN
  Abstrae el acceso a datos. Todos los módulos usan repositorios
  en lugar de queries SQLAlchemy directas, facilitando el testing
  y el cambio de BD sin tocar la lógica de negocio.

PATRÓN 2 — STRATEGY PATTERN
  El scoring de candidatos es intercambiable. Cada estrategia
  implementa la interfaz ScoringStrategy. El orquestador elige
  la estrategia sin conocer su implementación interna.

PATRÓN 3 — OBSERVER PATTERN
  El EventBus notifica a suscriptores cuando ocurre un evento
  (candidato_creado, flujo_completado, log_registrado).
  Los módulos se desacoplan: publican eventos, no llaman directamente.

PATRÓN 4 — FACTORY METHOD PATTERN
  AgenteFactory crea la instancia correcta de agente según el tipo
  solicitado. El orquestador nunca instancia agentes directamente.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional, Protocol
import json
from datetime import datetime


# ══════════════════════════════════════════════════════════════
# PATRÓN 1: REPOSITORY PATTERN
# ══════════════════════════════════════════════════════════════

class CandidatoRepository:
    """Repositorio que encapsula todo acceso a datos de Candidato."""

    def __init__(self, db):
        self._db = db

    def find_by_id(self, candidato_id: int) -> Optional[Any]:
        from .models import Candidato
        return self._db.query(Candidato).filter(Candidato.id == candidato_id).first()

    def find_by_email(self, email: str) -> Optional[Any]:
        from .models import Candidato
        return self._db.query(Candidato).filter(Candidato.email == email).first()

    def find_all(self) -> List[Any]:
        from .models import Candidato
        return self._db.query(Candidato).all()

    def save(self, candidato) -> Any:
        self._db.add(candidato)
        self._db.commit()
        self._db.refresh(candidato)
        return candidato

    def create(self, nombre: str, email: str, **kwargs) -> Any:
        from .models import Candidato
        c = Candidato(nombre=nombre, email=email, **kwargs)
        return self.save(c)

    def update(self, candidato, datos: Dict) -> Any:
        for k, v in datos.items():
            if hasattr(candidato, k) and v is not None:
                setattr(candidato, k, v)
        self._db.commit()
        self._db.refresh(candidato)
        return candidato

    def serialize(self, c) -> Dict:
        return {
            "id": c.id,
            "nombre": c.nombre,
            "email": c.email,
            "habilidades": c.habilidades,
            "anios_experiencia": c.anios_experiencia,
            "nivel_ingles": c.nivel_ingles,
            "expectativa_salarial": c.expectativa_salarial,
            "cargo_deseado": c.cargo_deseado,
        }


class LogRepository:
    """Repositorio que encapsula todo acceso a LogTrazabilidad."""

    def __init__(self, db):
        self._db = db

    def find_all(self) -> List[Any]:
        from .models import LogTrazabilidad
        return self._db.query(LogTrazabilidad).order_by(LogTrazabilidad.timestamp.desc()).all()

    def find_by_candidato(self, candidato_id: int) -> List[Any]:
        from .models import LogTrazabilidad
        return (
            self._db.query(LogTrazabilidad)
            .filter(LogTrazabilidad.candidato_id == candidato_id)
            .order_by(LogTrazabilidad.timestamp.asc())
            .all()
        )

    def create(self, **kwargs) -> Any:
        from .models import LogTrazabilidad
        log = LogTrazabilidad(timestamp=datetime.utcnow(), **kwargs)
        self._db.add(log)
        self._db.commit()
        self._db.refresh(log)
        return log

    def stats(self) -> Dict:
        logs = self.find_all()
        total = len(logs)
        if not total:
            return {"total": 0, "confianza_promedio": 0, "requieren_revision": 0, "candidatos_procesados": 0}
        return {
            "total": total,
            "confianza_promedio": round(sum(l.confianza for l in logs) / total, 1),
            "requieren_revision": sum(1 for l in logs if l.confianza < 65),
            "candidatos_procesados": len(set(l.candidato_id for l in logs if l.candidato_id)),
        }

    def serialize(self, l) -> Dict:
        return {
            "id": l.id,
            "agente": l.agente,
            "accion": l.accion,
            "candidato_id": l.candidato_id,
            "candidato_nombre": l.candidato.nombre if l.candidato else "—",
            "motivo": l.motivo,
            "confianza": l.confianza,
            "evaluacion": l.evaluacion,
            "entrada_json": l.entrada_json,
            "salida_json": l.salida_json,
            "timestamp": l.timestamp.strftime("%H:%M:%S") if l.timestamp else "—",
            "fecha": l.timestamp.strftime("%d/%m/%Y") if l.timestamp else "—",
        }


# ══════════════════════════════════════════════════════════════
# PATRÓN 2: STRATEGY PATTERN — Scoring de candidatos
# ══════════════════════════════════════════════════════════════

class ScoringStrategy(ABC):
    """Interfaz abstracta para estrategias de scoring."""

    @abstractmethod
    def calcular(self, candidato) -> Dict[str, Any]:
        """Retorna dict con score (0-100), gaps, confianza."""
        ...

    @property
    @abstractmethod
    def nombre(self) -> str: ...


class ScoringEstandar(ScoringStrategy):
    """Estrategia estándar: experiencia + inglés + habilidades."""

    @property
    def nombre(self) -> str:
        return "estandar"

    def calcular(self, candidato) -> Dict[str, Any]:
        habilidades = [h.strip().lower() for h in (candidato.habilidades or "").split(",")]
        score = 50
        gaps: List[str] = []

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
        if not any(p in (candidato.habilidades or "").lower() for p in palabras_blandas):
            gaps.append("habilidades blandas documentadas")
            score -= 5

        if candidato.cargo_deseado:
            score += 5

        score = max(0, min(100, score))
        confianza = 85 if not gaps else 70 if len(gaps) == 1 else 60
        return {"score": score, "gaps": gaps, "confianza": confianza,
                "habilidades_detectadas": habilidades}


class ScoringNuevoPerfil(ScoringStrategy):
    """Estrategia para perfiles nuevos (sin historial en BD).
    Es más permisiva: penaliza menos la falta de datos.
    """

    @property
    def nombre(self) -> str:
        return "nuevo_perfil"

    def calcular(self, candidato) -> Dict[str, Any]:
        score = 45
        gaps: List[str] = []

        habilidades = [h.strip().lower() for h in (candidato.habilidades or "").split(",") if h.strip()]
        if not habilidades:
            gaps.append("habilidades técnicas")
            score -= 10
        elif len(habilidades) >= 3:
            score += 10

        if candidato.anios_experiencia and candidato.anios_experiencia >= 1:
            score += 10

        if candidato.nivel_ingles and candidato.nivel_ingles not in ["No especificado", ""]:
            score += 10

        if candidato.cargo_deseado:
            score += 5

        score = max(20, min(100, score))
        confianza = 60
        return {"score": score, "gaps": gaps, "confianza": confianza,
                "habilidades_detectadas": habilidades}


class ScoringContext:
    """Contexto que usa una estrategia de scoring intercambiable."""

    def __init__(self, estrategia: ScoringStrategy = None):
        self._estrategia = estrategia or ScoringEstandar()

    def set_estrategia(self, estrategia: ScoringStrategy):
        self._estrategia = estrategia

    def ejecutar(self, candidato) -> Dict[str, Any]:
        resultado = self._estrategia.calcular(candidato)
        resultado["estrategia_usada"] = self._estrategia.nombre
        return resultado

    @staticmethod
    def para_candidato(candidato) -> "ScoringContext":
        """Factory method: elige la estrategia según el candidato."""
        # Si no tiene habilidades ni cargo, es nuevo perfil
        tiene_datos = bool(candidato.habilidades and candidato.cargo_deseado)
        estrategia = ScoringEstandar() if tiene_datos else ScoringNuevoPerfil()
        return ScoringContext(estrategia)


# ══════════════════════════════════════════════════════════════
# PATRÓN 3: OBSERVER PATTERN — EventBus
# ══════════════════════════════════════════════════════════════

class EventBus:
    """Bus de eventos singleton. Desacopla productores de consumidores."""

    _instance: Optional["EventBus"] = None
    _listeners: Dict[str, List[Callable]] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._listeners = {}
        return cls._instance

    def subscribe(self, evento: str, callback: Callable):
        self._listeners.setdefault(evento, []).append(callback)

    def publish(self, evento: str, payload: Dict):
        for cb in self._listeners.get(evento, []):
            try:
                cb(payload)
            except Exception:
                pass  # No bloquear el flujo por un listener fallido

    @classmethod
    def get(cls) -> "EventBus":
        return cls()


# Eventos disponibles
EVENTO_CANDIDATO_CREADO   = "candidato_creado"
EVENTO_CANDIDATO_UPDATED  = "candidato_actualizado"
EVENTO_FLUJO_COMPLETADO   = "flujo_completado"
EVENTO_LOG_REGISTRADO     = "log_registrado"


# ══════════════════════════════════════════════════════════════
# PATRÓN 4: FACTORY METHOD — Creación de agentes
# ══════════════════════════════════════════════════════════════

class AgenteBase(ABC):
    """Interfaz base para todos los agentes."""

    @abstractmethod
    def ejecutar(self, candidato, db) -> Dict[str, Any]: ...

    @property
    @abstractmethod
    def tipo(self) -> str: ...


class AgentePerfilWrapper(AgenteBase):
    @property
    def tipo(self) -> str: return "perfil"

    def ejecutar(self, candidato, db) -> Dict[str, Any]:
        from .agents.agente_perfil import ejecutar_agente_perfil
        return ejecutar_agente_perfil(candidato, db)


class AgenteVacantesWrapper(AgenteBase):
    @property
    def tipo(self) -> str: return "vacantes"

    def ejecutar(self, candidato, db) -> Dict[str, Any]:
        from .agents.agente_vacantes import ejecutar_agente_vacantes
        return ejecutar_agente_vacantes(candidato, db)


class AgentePostulacionWrapper(AgenteBase):
    @property
    def tipo(self) -> str: return "postulacion"

    def ejecutar(self, candidato, db) -> Dict[str, Any]:
        from .agents.agente_postulacion import ejecutar_agente_postulacion
        return ejecutar_agente_postulacion(candidato, db)


class AgenteSeguimientoWrapper(AgenteBase):
    @property
    def tipo(self) -> str: return "seguimiento"

    def ejecutar(self, candidato, db) -> Dict[str, Any]:
        from .agents.agente_seguimiento import ejecutar_agente_seguimiento
        return ejecutar_agente_seguimiento(candidato, db)


class AgenteFactory:
    """Factory que crea agentes por nombre sin exponer las clases concretas."""

    _registry: Dict[str, type] = {
        "perfil":      AgentePerfilWrapper,
        "vacantes":    AgenteVacantesWrapper,
        "postulacion": AgentePostulacionWrapper,
        "seguimiento": AgenteSeguimientoWrapper,
    }

    @classmethod
    def crear(cls, tipo: str) -> AgenteBase:
        klass = cls._registry.get(tipo.lower())
        if not klass:
            raise ValueError(f"Agente desconocido: '{tipo}'. Opciones: {list(cls._registry)}")
        return klass()

    @classmethod
    def tipos_disponibles(cls) -> List[str]:
        return list(cls._registry)
