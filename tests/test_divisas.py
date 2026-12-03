"""Pruebas de divisas.py (ExchangeRate-API simulado)."""
import pytest
import requests

import divisas
from errores import ErrorConexion, ErrorServicio, MonedaNoSoportada, TiempoAgotado


# --- Validaciones ------------------------------------------------------------
@pytest.mark.parametrize("texto, esperado", [("usd", "USD"), (" Gtq ", "GTQ"), ("EUR", "EUR")])
def test_codigo_valido(texto, esperado):
    assert divisas.normalizar_codigo(texto) == esperado


@pytest.mark.parametrize("texto", ["", "   ", "US", "DOLAR", "U$D", "123", "ÑÑÑ"])
def test_codigo_invalido(texto):
    with pytest.raises(ValueError):
        divisas.normalizar_codigo(texto)


@pytest.mark.parametrize("texto, esperado", [("100", 100), ("12,50", 12.5), ("0.01", 0.01)])
def test_cantidad_valida(texto, esperado):
    assert divisas.validar_cantidad(texto) == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["-5", "0", "abc", "", "nan", "inf", "1e400", "1e20", "12abc"])
def test_cantidad_invalida(texto):
    with pytest.raises(ValueError):
        divisas.validar_cantidad(texto)


# --- Conversión --------------------------------------------------------------
def test_usd_a_gtq(red):
    r = divisas.convertir(100, "usd", "gtq")
    assert r["resultado"] == pytest.approx(765.0)
    assert r["tasa"] == 7.65
    assert r["actualizado"] == "Tue, 01 Dec 2026 00:00:01 +0000"
    assert "/USD" in red.llamadas_a("divisas")[0][1]


@pytest.mark.parametrize("destino, tasa", [("GTQ", 7.65), ("EUR", 0.92), ("MXN", 17.2)])
def test_otras_monedas_del_proveedor(red, destino, tasa):
    assert divisas.convertir(10, "USD", destino)["resultado"] == pytest.approx(10 * tasa)


def test_misma_moneda_tasa_uno(red):
    assert divisas.convertir(50, "USD", "USD")["resultado"] == 50


def test_moneda_de_origen_no_admitida(red):
    red.divisas = {"result": "error", "error-type": "unsupported-code"}
    with pytest.raises(MonedaNoSoportada):
        divisas.convertir(10, "ZZZ", "USD")


def test_moneda_de_destino_no_admitida(red):
    with pytest.raises(MonedaNoSoportada):
        divisas.convertir(10, "USD", "QQQ")


def test_error_generico_del_proveedor(red):
    red.divisas = {"result": "error", "error-type": "quota-reached"}
    with pytest.raises(ErrorServicio):
        divisas.convertir(10, "USD", "GTQ")


def test_respuesta_sin_tasas(red):
    red.divisas = {"result": "success", "rates": {}}
    with pytest.raises(ErrorServicio):
        divisas.convertir(10, "USD", "GTQ")


def test_respuesta_con_forma_inesperada(red):
    red.divisas = ["no", "es", "un", "dict"]
    with pytest.raises(ErrorServicio):
        divisas.convertir(10, "USD", "GTQ")


@pytest.mark.parametrize("cantidad", [-1, 0, float("nan"), "100", None])
def test_convertir_rechaza_cantidades_invalidas_sin_llamar_a_la_red(red, cantidad):
    with pytest.raises(ValueError):
        divisas.convertir(cantidad, "USD", "GTQ")
    assert red.llamadas == []


def test_fecha_de_respaldo_si_falta_la_fecha_utc(red):
    del red.divisas["time_last_update_utc"]
    red.divisas["time_last_update_unix"] = 1764547201
    assert divisas.convertir(1, "USD", "GTQ")["actualizado"] == "1764547201"


# --- Errores de red ----------------------------------------------------------
def test_sin_internet(red):
    red.error = requests.exceptions.ConnectionError()
    with pytest.raises(ErrorConexion):
        divisas.convertir(10, "USD", "GTQ")


def test_timeout(red):
    red.error = requests.exceptions.Timeout()
    with pytest.raises(TiempoAgotado):
        divisas.convertir(10, "USD", "GTQ")


def test_error_http_y_json_invalido(red):
    red.status["divisas"] = 500
    with pytest.raises(ErrorServicio):
        divisas.convertir(10, "USD", "GTQ")
    red.status["divisas"] = 200
    red.json_invalido.add("divisas")
    with pytest.raises(ErrorServicio):
        divisas.convertir(10, "USD", "GTQ")


# --- Listado y formato -------------------------------------------------------
def test_listar_monedas_ordenadas(red):
    assert divisas.listar_monedas() == ["EUR", "GTQ", "MXN", "USD"]


def test_formato_muestra_tasa_y_fecha(red):
    texto = divisas.formatear_conversion(divisas.convertir(100, "USD", "GTQ"))
    for esperado in ("100.00 USD", "765.00 GTQ", "1 USD = 7.65 GTQ",
                     "Tue, 01 Dec 2026", "ExchangeRate-API"):
        assert esperado in texto
