import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 1. Determinar el directorio base de ejecución externa (para .env y carpetas de ejemplos)
if getattr(sys, 'frozen', False):
    # Si se ejecuta desde el ejecutable compilado (.exe)
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    # Si se ejecuta como script (con la estructura modular, config.py está en src/)
    current_dir = Path(__file__).resolve().parent
    if current_dir.name == "src":
        BASE_DIR = current_dir.parent
    else:
        BASE_DIR = current_dir

# 2. Determinar la carpeta de assets internos (plantilla.docx)
if getattr(sys, 'frozen', False):
    # En el .exe, los assets empaquetados se extraen en la carpeta temporal de PyInstaller (sys._MEIPASS)
    # sys._MEIPASS es definida automáticamente por PyInstaller en tiempo de ejecución
    ASSETS_DIR = Path(sys._MEIPASS) / "assets"
else:
    # En desarrollo local
    ASSETS_DIR = BASE_DIR / "assets"

# 3. Definir carpetas de ejemplos (se crearán al lado del launcher o del ejecutable)
DEFAULT_EXAMPLES_UTD_DIR = BASE_DIR / "Fuentes_Transformacion_Digital"
DEFAULT_EXAMPLES_UGDCI_DIR = BASE_DIR / "Fuentes_Gobierno_Datos"

# Rutas posibles para buscar el archivo .env
possible_env_paths = [
    BASE_DIR / ".env",
    BASE_DIR.parent / ".env",
    Path.home() / ".env"
]

# Cargar variables de entorno desde la primera ruta encontrada
for env_path in possible_env_paths:
    if env_path.exists():
        load_dotenv(dotenv_path=env_path)
        break

# Variable de entorno
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def reload_config():
    """Recarga el archivo .env y actualiza la API Key en memoria."""
    global GEMINI_API_KEY
    for env_path in possible_env_paths:
        if env_path.exists():
            load_dotenv(dotenv_path=env_path, override=True)
            break
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def validate_config():
    """
    Valida que la configuración necesaria para ejecutar la aplicación esté presente.
    Retorna (True, None) si es válida, o (False, mensaje_error) si no.
    """
    reload_config()  # Asegurar que leemos el valor más reciente
    if not GEMINI_API_KEY:
        return False, "La variable de entorno GEMINI_API_KEY no está configurada. Por favor, configúrela antes de iniciar la aplicación."
    return True, None
