"""
cache.py - Caché en memoria de las ciudades ya consultadas.

MEJORA DE RENDIMIENTO: api.py guarda aquí las coordenadas que Open-Meteo ya
devolvió. Si el usuario vuelve a buscar la misma ciudad, la respuesta es
instantánea y no se gasta una consulta a Internet (y también funciona si se
pierde la conexión durante la sesión).

Los datos viven solo mientras el programa está abierto: se borran al cerrarlo.
Solo se guardan nombres de ciudad/país y coordenadas (nada personal).
El clima, las tasas de cambio, las rutas y los recursos NO se guardan porque cambian.
"""

# Diccionario donde se guardan los resultados: {clave: valor}.
datos = {}


def get(clave):
    """Busca una clave en el caché.

    Parámetros:
        clave (str): la llave con la que se guardó el resultado.

    Devuelve:
        El valor guardado, o None si la clave no existe.
    """
    return datos.get(clave)


def set(clave, valor):
    """Guarda un resultado en el caché bajo una clave (reemplaza el anterior si existía).

    Parámetros:
        clave (str): la llave que identifica la búsqueda.
        valor: lo que se quiere recordar (por ejemplo, el diccionario de una ciudad).
    """
    datos[clave] = valor


def clear():
    """Borra todos los resultados guardados."""
    datos.clear()


def info():
    """Devuelve cuántos resultados hay guardados, por ejemplo ``{"entradas": 3}``."""
    return {"entradas": len(datos)}
