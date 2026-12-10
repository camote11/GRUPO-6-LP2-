"""Configuración del proyecto: carpetas, región/idioma de TMDB y lectura del token."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()   # lee el archivo .env y crea las variables de entorno

# Carpeta raíz del proyecto (sube dos niveles desde src/config.py)
RAIZ = Path(__file__).resolve().parent.parent

# >>> PUNTO DE INTEGRACIÓN: carpeta donde se guardan las respuestas crudas de las APIs.
# >>> Los módulos de mis compañeros pueden usarla también.
RUTA_DATOS = RAIZ / "datos"

# TMDB: cartelera de Perú y en español
REGION = "PE"
IDIOMA = "es-PE"


def obtener_token():
    """Devuelve el token de TMDB guardado en .env. Si no está, avisa qué hacer."""
    token = os.getenv("TMDB_TOKEN", "").strip()
    if token == "":
        raise ValueError("No se encontró TMDB_TOKEN. Copia .env.example como .env y pega tu token.")
    return token
