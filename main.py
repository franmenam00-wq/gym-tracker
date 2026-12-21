# ABRIR LA APP fastapi dev main.py
# SQLAlchemy: libreria que permite gestionar bases de datos SQL desde el código
# Framework que permite crear APIs en Python de alto rendimiento
from fastapi import FastAPI, Depends
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db
from datetime import date

# Instancia de la aplicación FastAPI
app = FastAPI()

# Definición del modelo de datos para una sesión de entrenamiento, 
# si recibe información que no cumpla con el modelo, FastAPI devuelve un error
class SessionIn(BaseModel):
    date: date          # fecha del entrenamiento
    name: str           # p. ej. "Pecho y tríceps"
    duration_min: int   # duración en minutos
    notes: str | None = None   # opcional

sessions = []           # almacén temporal en memoria mientras el servidor esté en funcionamiento

# Caso similar al anterior, pero para los ejercicios
class ExerciseIn(BaseModel):
    name: str

# Caso similar al anterior, pero para los sets de ejercicios
class SetIn(BaseModel):
    exercise_id: int
    reps: int
    weight_kg: float


#----------------- Endpoints de la API ------------------
# Un endpoint es una ruta de la API que recibe solicitudes HTTP y devuelve respuestas HTTP
# Este endpoint envia un objeto JSON que representa un ejercicio y lo agrega a la base de datos
@app.post("/exercises")
def create_exercise(exercise: ExerciseIn, db: Session = Depends(get_db)):
    existing = db.execute(text("SELECT id FROM exercises WHERE name = :name"),
                          exercise.model_dump()).first()
    if existing is not None:
        raise HTTPException(status_code=400, detail="Ese ejercicio ya existe")

    db.execute(text("INSERT INTO exercises (name) VALUES (:name)"),
               exercise.model_dump())
    db.commit()
    return exercise

# Este endpoint devuelve un JSON con todos los ejercicios almacenados en la base de datos
@app.get("/exercises")
def list_exercises(db: Session = Depends(get_db)):
    return db.execute(text("SELECT * FROM exercises")).mappings().all()

# Este endpoint envia un objeto JSON que representa un set de un ejercicio y lo agrega a la base de datos
@app.post("/sessions/{session_id}/sets")
def add_set(session_id: int, new_set: SetIn, db: Session = Depends(get_db)):
    session = db.execute(text("SELECT id FROM sessions WHERE id = :id"),
                         {"id": session_id}).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")

    exercise = db.execute(text("SELECT id FROM exercises WHERE id = :id"),
                          {"id": new_set.exercise_id}).first()
    if exercise is None:
        raise HTTPException(status_code=404, detail="Ejercicio no encontrado")

    db.execute(
        text("INSERT INTO sets (session_id, exercise_id, reps, weight_kg) "
             "VALUES (:session_id, :exercise_id, :reps, :weight_kg)"),
        {"session_id": session_id, **new_set.model_dump()},
    )
    db.commit()
    return new_set

# Este endpoint devuelve un JSON con la información de una sesión de entrenamiento y sus sets asociados
@app.get("/sessions/{session_id}")
def get_session(session_id: int, db: Session = Depends(get_db)):
    session = db.execute(text("SELECT * FROM sessions WHERE id = :id"),
                         {"id": session_id}).mappings().first()
    if session is None:
        raise HTTPException(status_code=404, detail="Sesión no encontrada")
    sets = db.execute(
        text("SELECT e.name AS exercise, st.reps, st.weight_kg "
             "FROM sets st JOIN exercises e ON e.id = st.exercise_id "
             "WHERE st.session_id = :id"),
        {"id": session_id},
    ).mappings().all()
    return {**session, "sets": sets}

# Recibe la sesión en JSON y la agrega a la lista de sesiones
@app.post("/sessions")
def create_session(session: SessionIn, db: Session = Depends(get_db)):
    db.execute(
        text("INSERT INTO sessions (date, name, duration_min, notes) "
             "VALUES (:date, :name, :duration_min, :notes)"),
        session.model_dump(),
    )
    db.commit()
    return session

# Endpoint para listar todas las sesiones de entrenamiento
# Devuelve un JSON con todas las sesiones almacenadas en memoria
@app.get("/sessions")
def list_sessions(db: Session = Depends(get_db)):
    rows = db.execute(text("SELECT * FROM sessions")).mappings().all()
    return rows