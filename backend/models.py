from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class Candidato(Base):
    __tablename__ = "candidatos"

    id                  = Column(Integer, primary_key=True, index=True)
    nombre              = Column(String, nullable=False)
    email               = Column(String, unique=True, nullable=False)
    habilidades         = Column(String)          # "React, Python, Git"
    anios_experiencia   = Column(Integer, default=0)
    nivel_ingles        = Column(String, default="No especificado")
    expectativa_salarial= Column(Integer, default=0)
    cargo_deseado       = Column(String)

    postulaciones       = relationship("Postulacion", back_populates="candidato")
    logs                = relationship("LogTrazabilidad", back_populates="candidato")


class Vacante(Base):
    __tablename__ = "vacantes"

    id          = Column(Integer, primary_key=True, index=True)
    titulo      = Column(String, nullable=False)
    empresa     = Column(String, nullable=False)
    requisitos  = Column(String)                  # "React, inglés B2, 3+ años"
    salario_min = Column(Integer, default=0)
    salario_max = Column(Integer, default=0)
    ubicacion   = Column(String)
    modalidad   = Column(String, default="Remoto") # Remoto / Híbrido / Presencial

    postulaciones = relationship("Postulacion", back_populates="vacante")
    logs          = relationship("LogTrazabilidad", back_populates="vacante")


class Postulacion(Base):
    __tablename__ = "postulaciones"

    id           = Column(Integer, primary_key=True, index=True)
    candidato_id = Column(Integer, ForeignKey("candidatos.id"), nullable=False)
    vacante_id   = Column(Integer, ForeignKey("vacantes.id"), nullable=False)
    estado       = Column(String, default="pendiente") # pendiente / enviada / rechazada
    score_match  = Column(Float, default=0.0)
    fecha        = Column(DateTime, default=datetime.utcnow)

    candidato = relationship("Candidato", back_populates="postulaciones")
    vacante   = relationship("Vacante",   back_populates="postulaciones")


class LogTrazabilidad(Base):
    __tablename__ = "log_trazabilidad"

    id           = Column(Integer, primary_key=True, index=True)
    candidato_id = Column(Integer, ForeignKey("candidatos.id"), nullable=True)
    vacante_id   = Column(Integer, ForeignKey("vacantes.id"),   nullable=True)
    agente       = Column(String, nullable=False)   # AgentePerfil / AgenteVacantes / etc
    accion       = Column(String, nullable=False)   # analizar_cv / buscar_vacantes / etc
    entrada_json = Column(Text)                     # JSON con los datos que recibió
    salida_json  = Column(Text)                     # JSON con lo que produjo
    motivo       = Column(Text)                     # Por qué tomó esa decisión
    confianza    = Column(Float, default=0.0)       # 0-100: qué tan seguro está el agente
    evaluacion   = Column(Text)                     # Qué tan buena fue la decisión
    timestamp    = Column(DateTime, default=datetime.utcnow)

    candidato = relationship("Candidato", back_populates="logs")
    vacante   = relationship("Vacante",   back_populates="logs")