"""
clima.py - Consulta del clima real con Open-Meteo (gratis, sin clave).

Dado un objeto Ciudad (ya geolocalizado por api.py) obtiene el clima actual
(temperatura, condiciones, humedad, viento) y un pronóstico de varios días.
El clima NO se guarda en caché porque cambia a cada hora.
"""

import api
import config
from errores import ErrorServicio

# Tabla oficial "WMO Weather interpretation codes" de Open-Meteo, en español.
CODIGOS_CLIMA = {
    0: "Despejado", 1: "Mayormente despejado", 2: "Parcialmente nublado", 3: "Nublado",
    45: "Niebla", 48: "Niebla con escarcha",
    51: "Llovizna ligera", 53: "Llovizna moderada", 55: "Llovizna densa",
    56: "Llovizna helada ligera", 57: "Llovizna helada densa",
    61: "Lluvia ligera", 63: "Lluvia moderada", 65: "Lluvia fuerte",
    66: "Lluvia helada ligera", 67: "Lluvia helada fuerte",
    71: "Nevada ligera", 73: "Nevada moderada", 75: "Nevada fuerte", 77: "Granos de nieve",
    80: "Chubascos ligeros", 81: "Chubascos moderados", 82: "Chubascos violentos",
    85: "Chubascos de nieve ligeros", 86: "Chubascos de nieve fuertes",
    95: "Tormenta", 96: "Tormenta con granizo ligero", 99: "Tormenta con granizo fuerte",
}

DIAS_PRONOSTICO = 4   # hoy + 3 días


def describir_codigo(codigo):
    """Traduce un weather_code a texto. Un código desconocido no rompe el programa."""
    if codigo is None:
        return "Condiciones no disponibles"
    try:
        return CODIGOS_CLIMA.get(int(codigo), f"Código desconocido ({codigo})")
    except (TypeError, ValueError):
        return f"Código desconocido ({codigo})"


def _numero_o_none(valor):
    return valor if isinstance(valor, (int, float)) and not isinstance(valor, bool) else None


def _armar_pronostico(diario):
    """Convierte el bloque 'daily' de la API en una lista de días."""
    if not isinstance(diario, dict):
        return []
    fechas = diario.get("time") or []
    dias = []
    for i, fecha in enumerate(fechas):
        def tomar(clave):
            serie = diario.get(clave) or []
            return serie[i] if i < len(serie) else None
        dias.append({
            "fecha": fecha,
            "maxima": _numero_o_none(tomar("temperature_2m_max")),
            "minima": _numero_o_none(tomar("temperature_2m_min")),
            "descripcion": describir_codigo(tomar("weather_code")),
            "prob_lluvia": _numero_o_none(tomar("precipitation_probability_max")),
        })
    return dias


def obtener_clima(ciudad):
    """Consulta el clima actual y el pronóstico de una Ciudad.

    Devuelve un dict con: temperatura, unidad_temp, descripcion, humedad,
    viento, unidad_viento, pronostico (lista, puede estar vacía).

    Lanza: ErrorConexion, TiempoAgotado o ErrorServicio.
    """
    datos = api.solicitar_json(
        config.URL_CLIMA,
        params={
            "latitude": ciudad.latitud,
            "longitude": ciudad.longitud,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
            "daily": ("weather_code,temperature_2m_max,temperature_2m_min,"
                      "precipitation_probability_max"),
            "forecast_days": DIAS_PRONOSTICO,
            "timezone": "auto",
        },
        servicio="el servicio meteorológico")

    actual = datos.get("current") if isinstance(datos, dict) else None
    if not isinstance(actual, dict) or _numero_o_none(actual.get("temperature_2m")) is None:
        raise ErrorServicio("El servicio meteorológico no devolvió datos del clima actual.")

    unidades = datos.get("current_units") or {}
    return {
        "temperatura": actual["temperature_2m"],
        "unidad_temp": unidades.get("temperature_2m", "°C"),
        "descripcion": describir_codigo(actual.get("weather_code")),
        "humedad": _numero_o_none(actual.get("relative_humidity_2m")),
        "viento": _numero_o_none(actual.get("wind_speed_10m")),
        "unidad_viento": unidades.get("wind_speed_10m", "km/h"),
        "pronostico": _armar_pronostico(datos.get("daily")),
    }


def formatear_clima(ciudad, clima):
    """Devuelve el texto listo para imprimir con el clima de una Ciudad."""
    lineas = [f"Ciudad:        {ciudad.nombre}, {ciudad.pais}",
              f"Temperatura:   {clima['temperatura']} {clima['unidad_temp']}",
              f"Condiciones:   {clima['descripcion']}"]
    if clima["humedad"] is not None:
        lineas.append(f"Humedad:       {clima['humedad']:g} %")
    else:
        lineas.append("Humedad:       no disponible")
    if clima["viento"] is not None:
        lineas.append(f"Viento:        {clima['viento']:g} {clima['unidad_viento']}")
    else:
        lineas.append("Viento:        no disponible")

    lineas.append("")
    if clima["pronostico"]:
        lineas.append("PRONÓSTICO:")
        for dia in clima["pronostico"]:
            maxima = f"{dia['maxima']:g}" if dia["maxima"] is not None else "?"
            minima = f"{dia['minima']:g}" if dia["minima"] is not None else "?"
            lluvia = (f"  lluvia {dia['prob_lluvia']:g}%"
                      if dia["prob_lluvia"] is not None else "")
            lineas.append(f"  {dia['fecha']}: {minima}/{maxima} {clima['unidad_temp']}  "
                          f"{dia['descripcion']}{lluvia}")
    else:
        lineas.append("PRONÓSTICO: no disponible")
    lineas.append("")
    lineas.append("Fuente: Open-Meteo (https://open-meteo.com)")
    return "\n".join(lineas)
