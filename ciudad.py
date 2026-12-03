"""
ciudad.py - Clase Ciudad (Paso 7: Programación Orientada a Objetos).

Agrupa los datos de una ciudad (nombre, país, latitud y longitud) y las
acciones relacionadas, como calcular la distancia hasta otra ciudad.
Valida sus datos al crearse. Importa solo ``utils`` (sin red ni menús).
"""

import utils


class Ciudad:
    """Una ciudad con nombre, país y coordenadas válidas.

    Atributos:
        nombre (str): nombre de la ciudad.
        pais (str): nombre del país.
        latitud (float): grados, entre -90 y 90.
        longitud (float): grados, entre -180 y 180.
        codigo_pais (str | None): código ISO de dos letras, si se conoce.
        region (str | None): estado, provincia o departamento, si se conoce.
    """

    def __init__(self, nombre, pais, latitud, longitud, codigo_pais=None, region=None):
        """Crea la ciudad. Lanza ValueError si algún dato no es válido."""
        self.nombre = self._validar_texto(nombre, "nombre")
        self.pais = self._validar_texto(pais, "país")
        self.latitud = self._validar_coordenada(latitud, "latitud", -90.0, 90.0)
        self.longitud = self._validar_coordenada(longitud, "longitud", -180.0, 180.0)
        self.codigo_pais = str(codigo_pais).upper() if codigo_pais else None
        self.region = str(region).strip() if region else None

    # -- validaciones ------------------------------------------------------
    @staticmethod
    def _validar_texto(valor, campo):
        """Comprueba que sea texto con contenido; devuelve el texto sin espacios sobrantes."""
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"El {campo} de la ciudad no puede estar vacío.")
        return " ".join(valor.split())

    @staticmethod
    def _validar_coordenada(valor, campo, minimo, maximo):
        """Comprueba que sea un número finito dentro del rango geográfico."""
        if isinstance(valor, bool):
            raise ValueError(f"La {campo} debe ser un número.")
        try:
            numero = float(valor)
        except (TypeError, ValueError):
            raise ValueError(f"La {campo} debe ser un número.") from None
        if numero != numero or numero in (float("inf"), float("-inf")):
            raise ValueError(f"La {campo} debe ser un número finito.")
        if not minimo <= numero <= maximo:
            raise ValueError(f"La {campo} debe estar entre {minimo:g} y {maximo:g}.")
        return numero

    # -- comportamiento ----------------------------------------------------
    def distancia_a(self, otra_ciudad):
        """Devuelve la distancia en línea recta (km, Haversine) hasta otra Ciudad."""
        self._exigir_ciudad(otra_ciudad)
        # La fórmula vive en utils.py: aquí no se reescribe.
        return utils.calcular_distancia(self.latitud, self.longitud,
                                        otra_ciudad.latitud, otra_ciudad.longitud)

    def es_mismo_lugar(self, otra_ciudad, tolerancia_km=1.0):
        """True si ambas ciudades están a menos de ``tolerancia_km`` una de otra."""
        return self.distancia_a(otra_ciudad) < tolerancia_km

    @staticmethod
    def _exigir_ciudad(otra):
        if not isinstance(otra, Ciudad):
            raise TypeError("Se esperaba un objeto Ciudad.")

    # -- conversión (para el caché y para crearla desde la API) --------------
    def to_dict(self):
        """Diccionario simple con los datos de la ciudad."""
        return {
            "nombre": self.nombre, "pais": self.pais,
            "latitud": self.latitud, "longitud": self.longitud,
            "codigo_pais": self.codigo_pais, "region": self.region,
        }

    @classmethod
    def from_dict(cls, datos):
        """Crea una Ciudad desde un diccionario. Lanza ValueError si faltan datos."""
        try:
            return cls(datos["nombre"], datos["pais"], datos["latitud"], datos["longitud"],
                       datos.get("codigo_pais"), datos.get("region"))
        except (KeyError, TypeError, AttributeError):
            raise ValueError("Datos de ciudad incompletos.") from None

    def __str__(self):
        """Texto legible, por ejemplo: 'Salt Lake City, Estados Unidos (40.7608, -111.8911)'."""
        return f"{self.nombre}, {self.pais} ({self.latitud:.4f}, {self.longitud:.4f})"

    def __repr__(self):
        return (f"Ciudad({self.nombre!r}, {self.pais!r}, "
                f"{self.latitud!r}, {self.longitud!r})")

    def __eq__(self, otra):
        if not isinstance(otra, Ciudad):
            return NotImplemented
        return (utils.normalizar_texto(self.nombre) == utils.normalizar_texto(otra.nombre)
                and utils.normalizar_texto(self.pais) == utils.normalizar_texto(otra.pais)
                and abs(self.latitud - otra.latitud) < 1e-6
                and abs(self.longitud - otra.longitud) < 1e-6)

    def __hash__(self):
        return hash((utils.normalizar_texto(self.nombre),
                     utils.normalizar_texto(self.pais),
                     round(self.latitud, 4), round(self.longitud, 4)))


# Solo se ejecuta al correr ciudad.py directamente (prueba rápida sin menú).
if __name__ == "__main__":
    origen = Ciudad("Salt Lake City", "Estados Unidos", 40.7608, -111.8910)
    destino = Ciudad("Ciudad de Guatemala", "Guatemala", 14.6407, -90.5133)
    print(origen)
    print(f"{origen.distancia_a(destino):,.2f} km en línea recta")
