from .database import SessionLocal
from .models import Vacante

def seed_data():
    db = SessionLocal()

    if db.query(Vacante).count() > 0:
        db.close()
        return

    vacantes = [
        Vacante(
            titulo="Desarrollador Frontend Senior",
            empresa="Rappi",
            requisitos="React, TypeScript, Node.js, inglés B2, 3+ años",
            salario_min=6000000, salario_max=9000000,
            ubicacion="Bogotá", modalidad="Híbrido"
        ),
        Vacante(
            titulo="Desarrollador Frontend Jr",
            empresa="Bancolombia",
            requisitos="React, CSS, Git, inglés B1, 1+ año",
            salario_min=3000000, salario_max=4500000,
            ubicacion="Medellín", modalidad="Híbrido"
        ),
        Vacante(
            titulo="Desarrollador Backend Python",
            empresa="Globant",
            requisitos="Python, FastAPI, Docker, PostgreSQL, inglés C1, 3+ años",
            salario_min=7000000, salario_max=10000000,
            ubicacion="Remoto", modalidad="Remoto"
        ),
        Vacante(
            titulo="Desarrollador Backend Sr",
            empresa="Addi",
            requisitos="Python, FastAPI, inglés C1, 5+ años",
            salario_min=9000000, salario_max=14000000,
            ubicacion="Bogotá", modalidad="Remoto"
        ),
        Vacante(
            titulo="Desarrollador Fullstack",
            empresa="Minka",
            requisitos="React, Node.js, inglés B1, 2+ años",
            salario_min=4500000, salario_max=7000000,
            ubicacion="Bogotá", modalidad="Remoto"
        ),
        Vacante(
            titulo="React Developer",
            empresa="Leal",
            requisitos="React, TypeScript, Git, 1+ año",
            salario_min=3500000, salario_max=5500000,
            ubicacion="Bogotá", modalidad="Presencial"
        ),
        Vacante(
            titulo="Desarrollador Frontend Sr",
            empresa="Frubana",
            requisitos="React, Vue, TypeScript, inglés B2, 4+ años",
            salario_min=7000000, salario_max=11000000,
            ubicacion="Bogotá", modalidad="Híbrido"
        ),
        Vacante(
            titulo="Desarrollador Frontend",
            empresa="Siigo",
            requisitos="React, CSS, Git, inglés A2, 2+ años",
            salario_min=4000000, salario_max=6000000,
            ubicacion="Bogotá", modalidad="Híbrido"
        ),
        Vacante(
            titulo="Ingeniero de Software",
            empresa="Platzi",
            requisitos="Python, PostgreSQL, Docker, inglés B2, 3+ años",
            salario_min=5500000, salario_max=8000000,
            ubicacion="Remoto", modalidad="Remoto"
        ),
        Vacante(
            titulo="Desarrollador Móvil Flutter",
            empresa="Movii",
            requisitos="Flutter, Dart, Firebase, inglés B1, 2+ años",
            salario_min=5000000, salario_max=7500000,
            ubicacion="Bogotá", modalidad="Híbrido"
        ),
    ]

    db.add_all(vacantes)
    db.commit()
    db.close()