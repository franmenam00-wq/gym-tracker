# ABRIR LA APP fastapi dev main.py
# SQLAlchemy: libreria que permite gestionar bases de datos SQL desde el código
# Framework que permite crear APIs en Python de alto rendimiento
import jwt
from jwt.exceptions import InvalidTokenError
from fastapi.security import OAuth2PasswordBearer
from fastapi import FastAPI, Depends
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session
from database import get_db
from datetime import date
from typing import Annotated
from fastapi.security import OAuth2PasswordRequestForm
from auth import hash_password, verify_password, create_access_token, SECRET_KEY, ALGORITHM

# Instancia de la aplicación FastAPI
app = FastAPI()

# Instancia de OAuth2PasswordBearer para manejar la autenticación mediante tokens JWT
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Función para obtener el usuario actual a partir del token de acceso
def get_current_user(token: Annotated[str, Depends(oauth2_scheme)],
                     db: Session = Depends(get_db)):
    error = HTTPException(status_code=401, detail="Token no válido",
                          headers={"WWW-Authenticate": "Bearer"})
    try:
        # Decodificar el token JWT y obtener el nombre de usuario
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
    except InvalidTokenError:
        raise error
    if username is None:
        raise error
    # Buscar el usuario en la base de datos a partir del nombre de usuario
    user = db.execute(
        text("SELECT id, username FROM users WHERE username = :u"),
        {"u": username},
    ).mappings().first()
    if user is None:
        raise error
    return user

# Endpoint para obtener información del usuario actual a partir del token de acceso
@app.get("/me")
def me(current_user = Depends(get_current_user)):
    return current_user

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
def add_set(session_id: int, new_set: SetIn,
            db: Session = Depends(get_db),
            current_user = Depends(get_current_user)):
    session = db.execute(
        text("SELECT id FROM sessions WHERE id = :id AND user_id = :uid"),
        {"id": session_id, "uid": current_user["id"]},
    ).first()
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
def get_session(session_id: int,
                db: Session = Depends(get_db),
                current_user = Depends(get_current_user)):
    session = db.execute(
        text("SELECT * FROM sessions WHERE id = :id AND user_id = :uid"),
        {"id": session_id, "uid": current_user["id"]},
    ).mappings().first()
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
def create_session(session: SessionIn,
                   db: Session = Depends(get_db),
                   current_user = Depends(get_current_user)):
    db.execute(
        text("INSERT INTO sessions (date, name, duration_min, notes, user_id) "
             "VALUES (:date, :name, :duration_min, :notes, :user_id)"),
        {**session.model_dump(), "user_id": current_user["id"]},
    )
    db.commit()
    return session

# Endpoint para listar todas las sesiones de entrenamiento
# Devuelve un JSON con todas las sesiones almacenadas en memoria
@app.get("/sessions")
def list_sessions(db: Session = Depends(get_db),
                  current_user = Depends(get_current_user)):
    return db.execute(
        text("SELECT * FROM sessions WHERE user_id = :uid"),
        {"uid": current_user["id"]},
    ).mappings().all()

#----------------- Endpoints de autenticación ------------------
class UserIn(BaseModel):
    username: str
    password: str

# Endpoint para registrar un nuevo usuario
@app.post("/register")
def register(user: UserIn, db: Session = Depends(get_db)):
    existing = db.execute(text("SELECT id FROM users WHERE username = :u"),
                          {"u": user.username}).first()
    if existing is not None:
        raise HTTPException(status_code=400, detail="Ese usuario ya existe")
    db.execute(
        text("INSERT INTO users (username, password_hash) VALUES (:u, :h)"),
        {"u": user.username, "h": hash_password(user.password)},
    )
    db.commit()
    return {"message": "Usuario creado"}

# Endpoint para iniciar sesión y obtener un token de acceso
@app.post("/token")
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()],
          db: Session = Depends(get_db)):
    row = db.execute(
        text("SELECT username, password_hash FROM users WHERE username = :u"),
        {"u": form.username},
    ).mappings().first()
    if row is None or not verify_password(form.password, row["password_hash"]):
        raise HTTPException(status_code=401,
                            detail="Usuario o contraseña incorrectos")
    return {"access_token": create_access_token(row["username"]),
            "token_type": "bearer"}

