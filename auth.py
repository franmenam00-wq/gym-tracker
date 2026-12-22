import os
from datetime import datetime, timedelta, timezone
import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

# Cargar variables de entorno desde el archivo .env
load_dotenv()
SECRET_KEY = os.environ["SECRET_KEY"]

# Algoritmo de cifrado para los tokens JWT
ALGORITHM = "HS256"

# Instancia de PasswordHash para manejar el hashing de contraseñas
password_hash = PasswordHash.recommended()

# Funciones para manejar el hashing de contraseñas y la creación de tokens JWT
def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)

def create_access_token(username: str, minutes: int = 30) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": username, "exp": expires},
                      SECRET_KEY, algorithm=ALGORITHM)