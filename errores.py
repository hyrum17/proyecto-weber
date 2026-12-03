"""
errores.py - Excepciones propias de LocalHelp.

Todas heredan de ``LocalHelpError`` para que main.py pueda capturarlas con un
solo ``except`` y mostrar un mensaje comprensible sin enseñar trazas técnicas.
Los fallos de red (ErrorConexion, TiempoAgotado, ErrorServicio) además heredan
del ``ConnectionError`` de Python: así ``except ConnectionError`` también los atrapa.
No importa ningún otro módulo del proyecto (evita importaciones circulares).
"""


class LocalHelpError(Exception):
    """Error base de la aplicación. ``str(error)`` es un mensaje apto para el usuario."""


class ErrorConexion(LocalHelpError, ConnectionError):
    """No hay conexión a Internet o no se puede alcanzar el servidor."""


class TiempoAgotado(LocalHelpError, ConnectionError):
    """El servicio externo no respondió dentro del tiempo máximo."""


class ErrorServicio(LocalHelpError, ConnectionError):
    """El servicio externo respondió con un error o con datos inesperados."""


class RutaNoDisponible(LocalHelpError):
    """No existe una ruta terrestre entre los dos puntos (por ejemplo, un océano)."""


class MonedaNoSoportada(LocalHelpError):
    """El proveedor de tasas no admite el código de moneda indicado."""
