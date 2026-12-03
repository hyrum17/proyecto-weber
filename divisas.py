"""
divisas.py - Conversor de monedas con tasas reales (ExchangeRate-API, endpoint abierto).

Admite cualquier moneda que ofrezca el proveedor (USD, GTQ, EUR y muchas más).
Siempre muestra la tasa usada y la fecha de actualización que informa el
proveedor. Las tasas no se guardan en disco para no mostrar datos viejos.
"""

import api
import config
import utils
from errores import ErrorServicio, MonedaNoSoportada

MONEDAS_SUGERIDAS = ("USD", "GTQ", "EUR")
MAXIMO_CANTIDAD = 1e15


def normalizar_codigo(texto):
    """Valida un código de moneda (3 letras) y lo devuelve en mayúsculas."""
    codigo = str(texto).strip().upper()
    if not codigo:
        raise ValueError("El código de moneda no puede estar vacío.")
    if len(codigo) != 3 or not codigo.isascii() or not codigo.isalpha():
        raise ValueError("Escribe un código de 3 letras, por ejemplo USD, GTQ o EUR.")
    return codigo


def validar_cantidad(texto):
    """Convierte la cantidad escrita a float. Rechaza letras, negativos, cero y valores enormes."""
    cantidad = utils.convertir_numero(texto)
    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero.")
    if cantidad > MAXIMO_CANTIDAD:
        raise ValueError("La cantidad es demasiado grande.")
    return cantidad


def obtener_tasas(base):
    """Pide al proveedor todas las tasas con respecto a la moneda ``base``.

    Devuelve: {"base", "tasas" (dict), "actualizado" (texto)}.
    Lanza: MonedaNoSoportada, ErrorConexion, TiempoAgotado o ErrorServicio.
    """
    base = normalizar_codigo(base)
    datos = api.solicitar_json(f"{config.URL_DIVISAS}/{base}",
                               servicio="el servicio de tasas de cambio")
    if not isinstance(datos, dict):
        raise ErrorServicio("El servicio de tasas devolvió datos inesperados.")
    if datos.get("result") != "success":
        if datos.get("error-type") in ("unsupported-code", "unknown-code", "malformed-request"):
            raise MonedaNoSoportada(f"La moneda «{base}» no está admitida por el proveedor.")
        raise ErrorServicio("El servicio de tasas no pudo devolver los datos.")
    tasas = datos.get("rates")
    if not isinstance(tasas, dict) or not tasas:
        raise ErrorServicio("El servicio de tasas no devolvió tasas.")
    actualizado = (datos.get("time_last_update_utc")
                   or str(datos.get("time_last_update_unix", "fecha no informada")))
    return {"base": base, "tasas": tasas, "actualizado": actualizado}


def convertir(cantidad, origen, destino):
    """Convierte ``cantidad`` de ``origen`` a ``destino`` con la tasa del proveedor.

    Devuelve: {"cantidad", "origen", "destino", "tasa", "resultado", "actualizado"}.
    """
    origen = normalizar_codigo(origen)
    destino = normalizar_codigo(destino)
    if not isinstance(cantidad, (int, float)) or cantidad != cantidad or cantidad <= 0:
        raise ValueError("La cantidad debe ser un número mayor que cero.")

    info = obtener_tasas(origen)
    tasa = info["tasas"].get(destino)
    if not isinstance(tasa, (int, float)) or isinstance(tasa, bool) or tasa <= 0:
        raise MonedaNoSoportada(f"La moneda «{destino}» no está admitida por el proveedor.")
    return {"cantidad": cantidad, "origen": origen, "destino": destino,
            "tasa": tasa, "resultado": cantidad * tasa,
            "actualizado": info["actualizado"]}


def listar_monedas(base="USD"):
    """Devuelve la lista ordenada de códigos que admite el proveedor."""
    return sorted(obtener_tasas(base)["tasas"].keys())


def formatear_conversion(c):
    """Texto listo para imprimir con el resultado de una conversión."""
    return "\n".join([
        f"Cantidad:       {c['cantidad']:,.2f} {c['origen']}",
        f"Equivale a:     {c['resultado']:,.2f} {c['destino']}",
        f"Tasa:           1 {c['origen']} = {c['tasa']:g} {c['destino']}",
        f"Actualizado:    {c['actualizado']}",
        "Fuente: ExchangeRate-API (https://www.exchangerate-api.com)",
    ])
