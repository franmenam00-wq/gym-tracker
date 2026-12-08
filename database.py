# Biblioteca para interactuar con el sistema operativo y leer variables de entorno
import os
# Biblioteca para cargar variables desde un archivo .env
from dotenv import load_dotenv
# Biblioteca para crear un motor de base de datos y sesiones de SQLAlchemy
from sqlalchemy import create_engine
# Biblioteca para crear sesiones de SQLAlchemy
from sqlalchemy.orm import sessionmaker

load_dotenv()  # lee el archivo .env

# Crea un motor de base de datos usando la URL de conexión desde las variables de entorno
engine = create_engine(os.environ["DATABASE_URL"])

# Crea una clase de sesión de SQLAlchemy que se vincula al motor de base de datos
SessionLocal = sessionmaker(bind=engine)

# Función para obtener una sesión de base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()