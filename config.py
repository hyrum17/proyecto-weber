"""
config.py - Configuración central de LocalHelp.

Lee valores opcionales de variables de entorno (o de un archivo ``.env`` junto a
este archivo). No contiene claves privadas: los servicios usados por defecto
(Open-Meteo, ExchangeRate-API abierta, OSRM y Overpass/OpenStreetMap) no
requieren clave. Si algún día se usa un servicio con clave, debe leerse aquí
desde el entorno y NUNCA escribirse en el código.
"""

import os

CARPETA_PROYECTO = os.path.dirname(os.path.abspath(__file__))


def _cargar_env(ruta):
    """Carga pares CLAVE=valor de un archivo .env sin pisar variables ya definidas."""
    if not os.path.isfile(ruta):
        return
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            for linea in archivo:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                clave, _, valor = linea.partition("=")
                os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))
    except OSError:
        pass  # Sin .env se usan los valores por defecto.


_cargar_env(os.path.join(CARPETA_PROYECTO, ".env"))


def numero_positivo(nombre, por_defecto):
    """Lee un número > 0 del entorno; si es inválido usa el valor por defecto."""
    try:
        valor = float(os.environ.get(nombre, por_defecto))
        return valor if valor > 0 else por_defecto
    except (TypeError, ValueError):
        return por_defecto


# --- Rutas de datos -------------------------------------------------------
DATA_DIR = os.environ.get("LOCALHELP_DATA_DIR") or os.path.join(CARPETA_PROYECTO, "data")
RUTA_SOLICITUDES = os.path.join(DATA_DIR, "solicitudes.json")

# --- Servicios externos (se pueden cambiar desde .env) ---------------------
URL_GEOCODING = os.environ.get(
    "URL_GEOCODING", "https://geocoding-api.open-meteo.com/v1/search")
URL_CLIMA = os.environ.get(
    "URL_CLIMA", "https://api.open-meteo.com/v1/forecast")
URL_DIVISAS = os.environ.get(
    "URL_DIVISAS", "https://open.er-api.com/v6/latest")
URL_RUTAS = os.environ.get(
    "URL_RUTAS", "https://router.project-osrm.org/route/v1/driving")
URL_OVERPASS = os.environ.get(
    "URL_OVERPASS", "https://overpass-api.de/api/interpreter")

TIEMPO_MAXIMO_SEG = numero_positivo("TIEMPO_MAXIMO_SEG", 10.0)
TIEMPO_MAXIMO_OVERPASS_SEG = numero_positivo("TIEMPO_MAXIMO_OVERPASS_SEG", 40.0)

# Identificación educada ante los servicios públicos (sin datos personales).
USER_AGENT = os.environ.get("LOCALHELP_USER_AGENT", "LocalHelp-proyecto-educativo/1.0")

# --- Categorías de ayuda (las comparten recursos.py y solicitudes.py) -------
CATEGORIAS = {
    "1": "Bancos de alimentos",
    "2": "Refugios",
    "3": "Centros de salud comunitarios",
    "4": "Centros educativos",
    "5": "Servicios sociales",
    "6": "Organizaciones de asistencia",
}

# --- Estados posibles de una solicitud -------------------------------------
ESTADOS = ("pendiente", "en proceso", "completada", "cancelada")
