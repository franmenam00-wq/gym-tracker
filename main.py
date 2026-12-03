# Framework que permite crear APIs en Python de alto rendimiento
from fastapi import FastAPI
from pydantic import BaseModel
from datetime import date

# Instancia de la aplicación FastAPI
app = FastAPI()

# Definición del modelo de datos para una sesión de entrenamiento
class Session(BaseModel):
    date: date          # fecha del entrenamiento
    name: str           # p. ej. "Pecho y tríceps"
    duration_min: int   # duración en minutos
    notes: str | None = None   # opcional

sessions = []           # almacén temporal en memoria

# Endpoint: ubicación digital donde una API recibe llamadas de sus homonimas

# Endpoints de la API
@app.post("/sessions")
def create_session(session: Session):
    sessions.append(session)
    return session

# Endpoint para listar todas las sesiones de entrenamiento
@app.get("/sessions")
def list_sessions():
    return sessions