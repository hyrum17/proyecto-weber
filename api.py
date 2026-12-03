"""
api.py - Acceso a servicios externos de geolocalización y rutas.

Responsabilidades:
  * ``solicitar_json``: ÚNICO punto donde se hacen peticiones HTTP. Traduce los
    fallos de ``requests`` a excepciones propias (ErrorConexion, TiempoAgotado,
    ErrorServicio). clima.py, divisas.py y recursos.py lo reutilizan.
  * ``obtener_coordenadas``: geocodificación (Open-Meteo) -> dict con las coordenadas,
    ``None`` si la ciudad no existe, ``ConnectionError`` si falla la red.
  * ``obtener_ruta_terrestre``: tiempo y distancia por carretera (OSRM).

Importa: config, cache, ciudad, errores, utils. Nadie de ellos importa api.py.
"""

import requests

import cache
import config
import utils
from ciudad import Ciudad
from errores import ErrorConexion, ErrorServicio, RutaNoDisponible, TiempoAgotado

# Nombres alternativos frecuentes -> código ISO. Ayudan a que "EE.UU." o
# "United States" coincidan con el país que devuelve la API.
ALIAS_PAISES = {
    "usa": "US", "us": "US", "eeuu": "US", "ee uu": "US", "estados unidos": "US",
    "estados unidos de america": "US", "united states": "US",
    "united states of america": "US", "america": "US",
    "uk": "GB", "reino unido": "GB", "gran bretana": "GB", "inglaterra": "GB",
    "united kingdom": "GB", "great britain": "GB", "england": "GB",
    "espana": "ES", "spain": "ES", "mexico": "MX", "alemania": "DE", "germany": "DE",
    "francia": "FR", "france": "FR", "italia": "IT", "italy": "IT",
    "japon": "JP", "japan": "JP", "brasil": "BR", "brazil": "BR",
    "peru": "PE", "canada": "CA", "china": "CN", "rusia": "RU", "russia": "RU",
    "guatemala": "GT", "el salvador": "SV", "honduras": "HN",
    "costa rica": "CR", "panama": "PA", "colombia": "CO", "argentina": "AR",
    "chile": "CL", "ecuador": "EC", "bolivia": "BO", "venezuela": "VE",
}


# ---------------------------------------------------------------------------
# Capa HTTP
# ---------------------------------------------------------------------------
def solicitar_json(url, params=None, metodo="GET", datos=None, tiempo_max=None,
                   servicio="el servicio externo"):
    """Hace una petición HTTP y devuelve el JSON recibido.

    Parámetros:
        url (str): dirección completa.
        params (dict): parámetros de consulta.
        metodo (str): 'GET' o 'POST'.
        datos (dict): cuerpo del POST (formulario).
        tiempo_max (float): segundos de espera máxima.
        servicio (str): nombre legible para los mensajes de error.

    Lanza:
        TiempoAgotado, ErrorConexion o ErrorServicio (nunca excepciones de requests).
    """
    tiempo_max = tiempo_max or config.TIEMPO_MAXIMO_SEG
    cabeceras = {"User-Agent": config.USER_AGENT}
    try:
        if metodo.upper() == "POST":
            respuesta = requests.post(url, params=params, data=datos,
                                      headers=cabeceras, timeout=tiempo_max)
        else:
            respuesta = requests.get(url, params=params,
                                     headers=cabeceras, timeout=tiempo_max)
    except requests.exceptions.Timeout:
        raise TiempoAgotado(f"{servicio.capitalize()} no respondió a tiempo. "
                            "Inténtalo de nuevo en unos minutos.") from None
    except requests.exceptions.ConnectionError:
        raise ErrorConexion("No hay conexión a Internet o no se pudo alcanzar "
                            f"{servicio}. Revisa tu conexión.") from None
    except requests.exceptions.RequestException:
        raise ErrorConexion(f"No se pudo completar la consulta a {servicio}.") from None

    if respuesta.status_code == 429:
        raise ErrorServicio(f"{servicio.capitalize()} recibió demasiadas consultas. "
                            "Espera un momento e inténtalo otra vez.")
    if respuesta.status_code >= 400:
        raise ErrorServicio(f"{servicio.capitalize()} devolvió un error "
                            f"(código {respuesta.status_code}).")
    try:
        return respuesta.json()
    except ValueError:
        raise ErrorServicio(f"{servicio.capitalize()} devolvió una respuesta "
                            "que no se puede interpretar.") from None


# ---------------------------------------------------------------------------
# Geocodificación (Paso 5)
# ---------------------------------------------------------------------------
def normalizar_llave(ciudad, pais):
    """Convierte lo que escribió el usuario en una llave única para el caché.

    "Ogden" + "Estados Unidos" y "  OGDEN " + "estados unídos" dan la MISMA llave;
    si no, el caché casi nunca acertaría.
    """
    return f"{utils.normalizar_texto(ciudad)}|{utils.normalizar_texto(pais)}"


def _pais_coincide(resultado, pais_normalizado):
    """True si el país escrito corresponde al país del resultado de la API."""
    codigo = (resultado.get("country_code") or "").upper()
    if utils.normalizar_texto(resultado.get("country", "")) == pais_normalizado:
        return True
    if codigo and codigo.lower() == pais_normalizado:
        return True
    return bool(codigo) and ALIAS_PAISES.get(pais_normalizado) == codigo


def buscar_ubicacion(ciudad, idioma="es"):
    """Pide a Open-Meteo (Geocoding) las coincidencias para un nombre de ciudad.

    Devuelve la lista ``results`` de la respuesta (vacía si no hay coincidencias).
    Lanza ErrorConexion, TiempoAgotado o ErrorServicio (todas son ConnectionError).
    """
    datos = solicitar_json(
        config.URL_GEOCODING,
        params={"name": ciudad, "count": 50, "language": idioma, "format": "json"},
        servicio="el servicio de geolocalización")   # requests.get(..., timeout=10)
    if not isinstance(datos, dict):
        raise ErrorServicio("El servicio de geolocalización devolvió datos inesperados.")
    # Ojo: la API contesta 200 aunque no encuentre nada; entonces no hay 'results'.
    return datos.get("results") or []


def obtener_coordenadas(ciudad, pais):
    """Busca una ciudad de un país y devuelve sus coordenadas listas para usar.

    Primero consulta el caché (cache.py): si ya se buscó, no usa Internet.

    Parámetros:
        ciudad (str): nombre de la ciudad.
        pais (str): nombre del país (en español, inglés, código o alias como "EE.UU.").

    Devuelve:
        dict: con nombre, pais, latitud, longitud, codigo_pais, region y desde_cache.
        None: si la ciudad no existe, o no existe en ese país.

    Lanza:
        ValueError: ciudad o país vacíos o inválidos.
        ConnectionError (ErrorConexion, TiempoAgotado o ErrorServicio): falla la red.
    """
    ciudad_txt = utils.validar_texto_lugar(ciudad, "ciudad")
    pais_txt = utils.validar_texto_lugar(pais, "país")
    llave = normalizar_llave(ciudad_txt, pais_txt)

    guardado = cache.get(llave)
    if guardado is not None:
        copia = dict(guardado)          # copia, para no alterar lo guardado
        copia["desde_cache"] = True
        return copia

    pais_norm = utils.normalizar_texto(pais_txt)
    resultados = buscar_ubicacion(ciudad_txt, "es")
    if not resultados:
        return None                     # la ciudad no existe
    coincidencias = [r for r in resultados if _pais_coincide(r, pais_norm)]
    if not coincidencias:
        # El país pudo escribirse en inglés: se repite la consulta en ese idioma.
        coincidencias = [r for r in buscar_ubicacion(ciudad_txt, "en")
                         if _pais_coincide(r, pais_norm)]
    if not coincidencias:
        return None                     # existe, pero no en ese país

    # Si hay varias coincidencias en el país, se usa la de mayor población.
    mejor = max(coincidencias, key=lambda r: r.get("population") or 0)
    try:
        encontrada = Ciudad(mejor.get("name") or ciudad_txt, mejor.get("country") or pais_txt,
                            mejor.get("latitude"), mejor.get("longitude"),
                            mejor.get("country_code"), mejor.get("admin1"))
    except ValueError:
        raise ErrorServicio("El servicio devolvió coordenadas inválidas.") from None

    resultado = encontrada.to_dict()
    cache.set(llave, resultado)         # se guarda para la próxima vez
    nuevo = dict(resultado)
    nuevo["desde_cache"] = False
    return nuevo


# ---------------------------------------------------------------------------
# Rutas terrestres
# ---------------------------------------------------------------------------
def obtener_ruta_terrestre(origen, destino):
    """Consulta el tiempo y la distancia por carretera entre dos Ciudad (OSRM).

    Devuelve:
        dict: {"duracion_s": float, "distancia_km": float}

    Lanza:
        RutaNoDisponible: no existe ruta terrestre (por ejemplo, hay un océano).
        ErrorConexion / TiempoAgotado / ErrorServicio: fallos del servicio.
    """
    coordenadas = (f"{origen.longitud:.6f},{origen.latitud:.6f};"
                   f"{destino.longitud:.6f},{destino.latitud:.6f}")
    url = f"{config.URL_RUTAS}/{coordenadas}"
    datos = solicitar_json(url, params={"overview": "false"},
                           servicio="el servicio de rutas")
    if not isinstance(datos, dict):
        raise ErrorServicio("El servicio de rutas devolvió datos inesperados.")

    codigo = datos.get("code")
    if codigo in ("NoRoute", "NoSegment"):
        raise RutaNoDisponible("No existe una ruta terrestre entre estos lugares.")
    rutas = datos.get("routes")
    if codigo != "Ok" or not rutas:
        raise ErrorServicio("El servicio de rutas no pudo calcular el recorrido.")
    try:
        return {"duracion_s": float(rutas[0]["duration"]),
                "distancia_km": float(rutas[0]["distance"]) / 1000.0}
    except (KeyError, TypeError, ValueError):
        raise ErrorServicio("El servicio de rutas devolvió datos incompletos.") from None
