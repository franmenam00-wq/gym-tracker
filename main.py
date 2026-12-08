# SQLAlchemy: libreria que permite gestionar bases de datos SQL desde el código
# Framework que permite crear APIs en Python de alto rendimiento
from fastapi import FastAPI, Depends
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

# Endpoint: ubicación digital donde una API recibe llamadas de sus homonimas

# Endpoints de la API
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