"""
utils.py - Funciones de apoyo sin dependencias de red.

Contiene:
  * cálculo de distancia (Haversine), conversión a millas, velocidades y tiempos;
  * normalización de texto;
  * funciones de lectura de datos del usuario con validación (``pedir_*``).

Solo importa ``config`` (que no importa nada del proyecto).
"""

import math
import unicodedata

import config

RADIO_TIERRA_KM = 6371.0         # radio medio de la Tierra (km)
KM_A_MILLAS = 0.621371           # 1 km = 0.621371 millas
PALABRA_CANCELAR = "cancelar"    # escribirla en cualquier pregunta vuelve al menú

# Velocidades medias para las estimaciones de tiempo (km/h). Se pueden cambiar
# con las variables de entorno VELOCIDAD_AVION_KMH y VELOCIDAD_AUTO_KMH (.env).
VELOCIDAD_AVION = config.numero_positivo("VELOCIDAD_AVION_KMH", 800.0)   # crucero de un avión comercial
VELOCIDAD_AUTO = config.numero_positivo("VELOCIDAD_AUTO_KMH", 80.0)      # promedio razonable en carretera

UNIDADES = {
    "km": "km", "kms": "km", "kilometro": "km", "kilometros": "km",
    "k": "km", "kilómetro": "km", "kilómetros": "km",
    "mi": "millas", "milla": "millas", "millas": "millas", "m": "millas",
}


class OperacionCancelada(Exception):
    """El usuario escribió 'cancelar' y quiere volver al menú principal."""


# ---------------------------------------------------------------------------
# Cálculos (no usan input() ni print(): se pueden probar por separado)
# ---------------------------------------------------------------------------
def calcular_distancia(lat1, lon1, lat2, lon2):
    """Distancia en línea recta (km) entre dos puntos, con la fórmula de Haversine.

    Parámetros: latitud y longitud de cada punto, en grados decimales.
    Devuelve: kilómetros (float).
    """
    # La fórmula necesita los ángulos en radianes.
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    # min(1, ...) evita un error de redondeo con puntos casi antípodas.
    return 2 * RADIO_TIERRA_KM * math.asin(min(1.0, math.sqrt(a)))


def km_a_millas(km):
    """Convierte kilómetros a millas (km × 0.621371)."""
    return km * KM_A_MILLAS


def calcular_tiempo(distancia_km, velocidad_kmh):
    """Tiempo en horas decimales = distancia / velocidad. La velocidad debe ser > 0."""
    if velocidad_kmh <= 0:
        raise ValueError("La velocidad debe ser mayor que cero.")
    if distancia_km < 0:
        raise ValueError("La distancia no puede ser negativa.")
    return distancia_km / velocidad_kmh


def formatear_tiempo(horas):
    """Convierte horas decimales a texto 'X h Y min' (por ejemplo 3.5 -> '3 h 30 min')."""
    if horas is None:
        return "no disponible"
    if horas < 0:
        raise ValueError("El tiempo no puede ser negativo.")
    total_minutos = round(horas * 60)
    horas_enteras, minutos = divmod(total_minutos, 60)   # nunca sale '60 min'
    return f"{horas_enteras} h {minutos} min"


def segundos_a_horas(segundos):
    """Convierte segundos a horas decimales."""
    return segundos / 3600.0


def formatear_numero(valor, decimales=2):
    """Formato con separador de miles y decimales fijos (3,478.52)."""
    return f"{valor:,.{decimales}f}"


# ---------------------------------------------------------------------------
# Texto y validación
# ---------------------------------------------------------------------------
def normalizar_texto(texto):
    """Minúsculas, sin acentos, sin signos y sin espacios repetidos."""
    texto = unicodedata.normalize("NFD", str(texto).strip().lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    limpio = "".join(c if (c.isalnum() or c.isspace()) else " " for c in texto)
    return " ".join(limpio.split())


def normalizar_unidad(texto):
    """Devuelve 'km' o 'millas'; lanza ValueError si la unidad no es válida."""
    clave = normalizar_texto(texto)
    if clave in UNIDADES:
        return UNIDADES[clave]
    raise ValueError("Unidad no válida. Escribe 'km' o 'millas'.")


def validar_texto_lugar(texto, etiqueta):
    """Valida un nombre de ciudad o país: no vacío, sin solo espacios, con letras."""
    limpio = " ".join(str(texto).split())
    if not limpio:
        raise ValueError(f"El campo «{etiqueta}» no puede estar vacío.")
    if len(limpio) < 2:
        raise ValueError(f"El campo «{etiqueta}» debe tener al menos 2 caracteres.")
    if not any(c.isalpha() for c in limpio):
        raise ValueError(f"El campo «{etiqueta}» debe contener letras.")
    if len(limpio) > 80:
        raise ValueError(f"El campo «{etiqueta}» es demasiado largo (máximo 80 caracteres).")
    return limpio


def resolver_categoria(texto):
    """Devuelve el nombre de la categoría a partir del número del menú o de su nombre.

    Lanza ValueError si no corresponde a ninguna categoría.
    """
    t = normalizar_texto(texto)
    if t in config.CATEGORIAS:
        return config.CATEGORIAS[t]
    for nombre in config.CATEGORIAS.values():
        if t and t == normalizar_texto(nombre):
            return nombre
    raise ValueError(f"Categoría no válida. Elige un número del 1 al {len(config.CATEGORIAS)}.")


def convertir_numero(texto):
    """Convierte texto a número finito. Acepta coma decimal. Lanza ValueError si no es número."""
    limpio = str(texto).strip().replace(" ", "")
    if "," in limpio and "." in limpio:
        limpio = limpio.replace(",", "")          # 1,234.50 -> 1234.50
    else:
        limpio = limpio.replace(",", ".")          # 12,5 -> 12.5
    try:
        numero = float(limpio)
    except ValueError:
        raise ValueError("Escribe un número válido (por ejemplo 100 o 12.50).") from None
    if math.isnan(numero) or math.isinf(numero):
        raise ValueError("Escribe un número finito.")
    return numero


# ---------------------------------------------------------------------------
# Lectura interactiva (usan input(); repiten la pregunta hasta que sea válida)
# ---------------------------------------------------------------------------
def leer(prompt):
    """input() que convierte 'cancelar' en OperacionCancelada."""
    respuesta = input(prompt)
    if respuesta.strip().lower() == PALABRA_CANCELAR:
        raise OperacionCancelada()
    return respuesta


def pedir_con_validacion(prompt, validador):
    """Pregunta hasta que ``validador(texto)`` no lance ValueError. Devuelve su resultado."""
    while True:
        try:
            return validador(leer(prompt))
        except ValueError as error:
            print(f"  [!] {error}")


def pedir_lugar(prompt, etiqueta):
    """Pide una ciudad o un país y lo valida."""
    return pedir_con_validacion(prompt, lambda t: validar_texto_lugar(t, etiqueta))


def pedir_unidad(prompt="Unidad de distancia (km / millas): "):
    """Pide la unidad y la repite si no es 'km' o 'millas'."""
    return pedir_con_validacion(prompt, normalizar_unidad)


def pedir_numero_positivo(prompt, permitir_cero=False):
    """Pide un número; rechaza letras, negativos (y cero si no se permite)."""
    def validar(texto):
        numero = convertir_numero(texto)
        if numero < 0 or (numero == 0 and not permitir_cero):
            raise ValueError("La cantidad debe ser un número positivo.")
        return numero
    return pedir_con_validacion(prompt, validar)


def pedir_si_no(prompt):
    """Pregunta sí/no. Devuelve True para sí."""
    def validar(texto):
        t = normalizar_texto(texto)
        if t in ("s", "si", "y", "yes"):
            return True
        if t in ("n", "no"):
            return False
        raise ValueError("Responde 's' (sí) o 'n' (no).")
    return pedir_con_validacion(prompt, validar)


def linea(caracter="-", ancho=60):
    """Separador visual."""
    return caracter * ancho


def titulo(texto, ancho=60):
    """Imprime un título centrado entre separadores."""
    print("\n" + linea("=", ancho))
    print(texto.center(ancho))
    print(linea("=", ancho))
