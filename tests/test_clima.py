"""Pruebas de clima.py (Open-Meteo simulado)."""
import pytest
import requests

import clima
from ciudad import Ciudad
from errores import ErrorConexion, ErrorServicio, TiempoAgotado


@pytest.fixture
def madrid():
    return Ciudad("Madrid", "España", 40.4165, -3.70256)


def test_clima_completo(red, madrid):
    c = clima.obtener_clima(madrid)
    assert c["temperatura"] == 12.4 and c["unidad_temp"] == "°C"
    assert c["descripcion"] == "Nublado"
    assert c["humedad"] == 55
    assert c["viento"] == 9.5 and c["unidad_viento"] == "km/h"
    assert len(c["pronostico"]) == 2
    assert c["pronostico"][1] == {"fecha": "2026-12-02", "maxima": 11.5, "minima": 2.5,
                                  "descripcion": "Lluvia ligera", "prob_lluvia": 70}


def test_envia_coordenadas_y_variables_pedidas(red, madrid):
    clima.obtener_clima(madrid)
    params = red.llamadas_a("clima")[0][2]
    assert params["latitude"] == 40.4165 and params["longitude"] == -3.70256
    for variable in ("temperature_2m", "relative_humidity_2m", "wind_speed_10m", "weather_code"):
        assert variable in params["current"]
    assert "temperature_2m_max" in params["daily"]


def test_sin_pronostico_no_falla(red, madrid):
    del red.clima["daily"]
    c = clima.obtener_clima(madrid)
    assert c["pronostico"] == []
    assert "PRONÓSTICO: no disponible" in clima.formatear_clima(madrid, c)


def test_faltan_humedad_y_viento(red, madrid):
    red.clima["current"] = {"temperature_2m": 5.0, "weather_code": 0}
    c = clima.obtener_clima(madrid)
    assert c["humedad"] is None and c["viento"] is None
    texto = clima.formatear_clima(madrid, c)
    assert "Humedad:       no disponible" in texto and "Viento:        no disponible" in texto


def test_respuesta_sin_clima_actual(red, madrid):
    red.clima = {"current_units": {}}
    with pytest.raises(ErrorServicio):
        clima.obtener_clima(madrid)


def test_respuesta_sin_temperatura(red, madrid):
    red.clima["current"] = {"weather_code": 3}
    with pytest.raises(ErrorServicio):
        clima.obtener_clima(madrid)


def test_codigo_desconocido_no_rompe():
    assert clima.describir_codigo(1234) == "Código desconocido (1234)"
    assert clima.describir_codigo(None) == "Condiciones no disponibles"
    assert clima.describir_codigo("x") == "Código desconocido (x)"
    assert clima.describir_codigo(0) == "Despejado"


def test_sin_internet(red, madrid):
    red.error = requests.exceptions.ConnectionError()
    with pytest.raises(ErrorConexion):
        clima.obtener_clima(madrid)


def test_timeout(red, madrid):
    red.error = requests.exceptions.Timeout()
    with pytest.raises(TiempoAgotado):
        clima.obtener_clima(madrid)


def test_error_http_y_json_invalido(red, madrid):
    red.status["clima"] = 500
    with pytest.raises(ErrorServicio):
        clima.obtener_clima(madrid)
    red.status["clima"] = 200
    red.json_invalido.add("clima")
    with pytest.raises(ErrorServicio):
        clima.obtener_clima(madrid)


def test_formato_muestra_todos_los_datos(red, madrid):
    texto = clima.formatear_clima(madrid, clima.obtener_clima(madrid))
    for esperado in ("Madrid, España", "12.4 °C", "Nublado", "55 %", "9.5 km/h",
                     "PRONÓSTICO", "2026-12-02", "Lluvia ligera", "lluvia 70%", "Open-Meteo"):
        assert esperado in texto
