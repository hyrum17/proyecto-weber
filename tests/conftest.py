"""
conftest.py - Preparación común de las pruebas.

* Aísla los archivos de datos en una carpeta temporal (nunca toca data/ real).
* BLOQUEA la red real: si una prueba intentara salir a Internet, falla.
* Ofrece ``RedFalsa``: un servidor simulado con respuestas con el mismo formato
  documentado de Open-Meteo, ExchangeRate-API, OSRM y Overpass.
* Ofrece ``escribir`` para simular lo que teclea el usuario.
"""

import os
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cache  # noqa: E402
import config  # noqa: E402


class RespuestaFalsa:
    """Imita a requests.Response lo justo para las pruebas."""

    def __init__(self, datos=None, status=200, json_valido=True):
        self._datos = datos
        self.status_code = status
        self._json_valido = json_valido

    def json(self):
        if not self._json_valido:
            raise ValueError("no es JSON")
        return self._datos


# --- Datos de ejemplo con el formato real de las APIs -----------------------
SLC = {"name": "Salt Lake City", "latitude": 40.76078, "longitude": -111.89105,
       "country_code": "US", "country": "Estados Unidos", "admin1": "Utah",
       "population": 186440}
GUATEMALA = {"name": "Ciudad de Guatemala", "latitude": 14.64072, "longitude": -90.51327,
             "country_code": "GT", "country": "Guatemala", "admin1": "Guatemala",
             "population": 994938}
MADRID = {"name": "Madrid", "latitude": 40.4165, "longitude": -3.70256,
          "country_code": "ES", "country": "España", "admin1": "Madrid",
          "population": 3255944}
PARIS_FR = {"name": "París", "latitude": 48.85341, "longitude": 2.3488,
            "country_code": "FR", "country": "Francia", "population": 2138551}
PARIS_TX = {"name": "Paris", "latitude": 33.66094, "longitude": -95.55551,
            "country_code": "US", "country": "Estados Unidos", "population": 24171}
HONOLULU = {"name": "Honolulu", "latitude": 21.30694, "longitude": -157.85833,
            "country_code": "US", "country": "Estados Unidos", "population": 371657}


class RedFalsa:
    """Servidor simulado. Cada atributo se puede cambiar dentro de una prueba."""

    def __init__(self):
        self.llamadas = []
        self.error = None          # excepción a lanzar en TODA llamada
        self.geo = {"salt lake city": [SLC], "ciudad de guatemala": [GUATEMALA],
                    "madrid": [MADRID], "paris": [PARIS_TX, PARIS_FR],
                    "honolulu": [HONOLULU]}
        self.geo_en = {}           # resultados en inglés (opcional)
        self.ruta = {"code": "Ok", "routes": [{"duration": 223200.0, "distance": 5400000.0}]}
        self.clima = {
            "current_units": {"temperature_2m": "°C", "wind_speed_10m": "km/h"},
            "current": {"temperature_2m": 12.4, "relative_humidity_2m": 55,
                        "wind_speed_10m": 9.5, "weather_code": 3},
            "daily": {"time": ["2026-12-01", "2026-12-02"],
                      "weather_code": [3, 61],
                      "temperature_2m_max": [14.0, 11.5],
                      "temperature_2m_min": [3.0, 2.5],
                      "precipitation_probability_max": [10, 70]}}
        self.divisas = {"result": "success", "base_code": "USD",
                        "time_last_update_utc": "Tue, 01 Dec 2026 00:00:01 +0000",
                        "rates": {"USD": 1, "GTQ": 7.65, "EUR": 0.92, "MXN": 17.2}}
        self.overpass = {"elements": []}
        self.status = {}           # {"geocoding"|"clima"|"divisas"|"ruta"|"overpass": código}
        self.json_invalido = set() # servicios que devuelven algo que no es JSON

    def _registrar(self, servicio, url, params, datos=None):
        self.llamadas.append((servicio, url, params, datos))
        if self.error is not None:
            raise self.error

    def _resp(self, servicio, cuerpo):
        return RespuestaFalsa(cuerpo, self.status.get(servicio, 200),
                              servicio not in self.json_invalido)

    def get(self, url, params=None, headers=None, timeout=None):
        if "geocoding" in url:
            self._registrar("geocoding", url, params)
            tabla = self.geo_en if params.get("language") == "en" and self.geo_en else self.geo
            nombre = params["name"].lower()
            cuerpo = {"results": tabla[nombre]} if nombre in tabla else {"generationtime_ms": 0.2}
            return self._resp("geocoding", cuerpo)
        if "forecast" in url:
            self._registrar("clima", url, params)
            return self._resp("clima", self.clima)
        if "er-api" in url:
            self._registrar("divisas", url, params)
            return self._resp("divisas", self.divisas)
        if "route" in url:
            self._registrar("ruta", url, params)
            return self._resp("ruta", self.ruta)
        raise AssertionError(f"URL inesperada en la prueba: {url}")

    def post(self, url, params=None, data=None, headers=None, timeout=None):
        assert "overpass" in url, f"POST inesperado: {url}"
        self._registrar("overpass", url, params, data)
        return self._resp("overpass", self.overpass)

    def llamadas_a(self, servicio):
        return [c for c in self.llamadas if c[0] == servicio]


@pytest.fixture(autouse=True)
def aislar_entorno(tmp_path, monkeypatch):
    """Datos en carpeta temporal, caché vacío y red real bloqueada en TODAS las pruebas."""
    cache.clear()
    monkeypatch.setattr(config, "DATA_DIR", str(tmp_path))
    monkeypatch.setattr(config, "RUTA_SOLICITUDES", str(tmp_path / "solicitudes.json"))

    def bloqueada(*args, **kwargs):
        raise AssertionError("Una prueba intentó usar la red real. Usa la fixture 'red'.")
    monkeypatch.setattr(requests, "get", bloqueada)
    monkeypatch.setattr(requests, "post", bloqueada)
    yield
    cache.clear()


@pytest.fixture
def red(monkeypatch):
    """Instala la red simulada (reemplaza requests.get/post)."""
    falsa = RedFalsa()
    monkeypatch.setattr(requests, "get", falsa.get)
    monkeypatch.setattr(requests, "post", falsa.post)
    return falsa


@pytest.fixture
def escribir(monkeypatch):
    """Simula lo que el usuario teclea: ``escribir(["1", "Madrid", ...])``.

    Si el programa pide más datos de los previstos lanza EOFError (así una
    prueba nunca se queda esperando para siempre).
    """
    def instalar(respuestas):
        cola = list(respuestas)
        preguntas = []

        def falso_input(prompt=""):
            preguntas.append(prompt)
            if not cola:
                raise EOFError("la prueba se quedó sin entradas simuladas")
            return cola.pop(0)

        monkeypatch.setattr("builtins.input", falso_input)
        return preguntas
    return instalar
