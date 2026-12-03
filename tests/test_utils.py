"""Pruebas de utils.py: distancias, unidades, formato de tiempos y validaciones."""
import math

import pytest

import utils


# --- Distancia (Haversine) ---------------------------------------------------
def test_haversine_madrid_paris():
    assert utils.calcular_distancia(40.4168, -3.7038, 48.8566, 2.3522) == pytest.approx(1053, abs=2)


def test_haversine_mismo_punto_es_cero():
    assert utils.calcular_distancia(10, 10, 10, 10) == 0


def test_haversine_es_simetrica():
    ida = utils.calcular_distancia(40.76, -111.89, 14.64, -90.51)
    vuelta = utils.calcular_distancia(14.64, -90.51, 40.76, -111.89)
    assert ida == pytest.approx(vuelta)


def test_haversine_puntos_antipodas_no_falla():
    assert utils.calcular_distancia(0, 0, 0, 180) == pytest.approx(math.pi * utils.RADIO_TIERRA_KM, rel=1e-6)


def test_haversine_salt_lake_guatemala():
    km = utils.calcular_distancia(40.76078, -111.89105, 14.64072, -90.51327)
    assert 3560 < km < 3570


# --- Conversión de unidades --------------------------------------------------
def test_km_a_millas():
    assert utils.km_a_millas(100) == pytest.approx(62.1371, abs=1e-3)


def test_factor_de_millas_es_el_pedido():
    assert utils.KM_A_MILLAS == 0.621371
    assert utils.km_a_millas(1) == pytest.approx(0.621371)
    assert utils.km_a_millas(0) == 0


def test_constantes_de_velocidad_por_defecto():
    assert utils.VELOCIDAD_AVION == 800 and utils.VELOCIDAD_AUTO == 80
    assert utils.VELOCIDAD_AVION > utils.VELOCIDAD_AUTO > 0


def test_calcular_distancia_es_la_funcion_del_mvp():
    """La función se llama calcular_distancia(lat1, lon1, lat2, lon2) y devuelve km."""
    assert utils.calcular_distancia(0, 0, 0, 1) == pytest.approx(111.19, abs=0.1)
    assert not hasattr(utils, "calcular_distancia_haversine")


@pytest.mark.parametrize("texto, esperado", [
    ("km", "km"), ("KM", "km"), (" Kilómetros ", "km"), ("kilometros", "km"),
    ("millas", "millas"), ("Millas", "millas"), ("mi", "millas"),
])
def test_normalizar_unidad_valida(texto, esperado):
    assert utils.normalizar_unidad(texto) == esperado


@pytest.mark.parametrize("texto", ["abc", "", "   ", "123", "metros"])
def test_normalizar_unidad_invalida(texto):
    with pytest.raises(ValueError):
        utils.normalizar_unidad(texto)


# --- Formato de tiempos ------------------------------------------------------
@pytest.mark.parametrize("horas, esperado", [
    (3.5, "3 h 30 min"), (0, "0 h 0 min"), (1, "1 h 0 min"),
    (4.4568, "4 h 27 min"), (62.0, "62 h 0 min"),
    (1.99999, "2 h 0 min"),            # nunca debe salir '1 h 60 min'
])
def test_formatear_tiempo(horas, esperado):
    assert utils.formatear_tiempo(horas) == esperado


def test_formatear_tiempo_none_y_negativo():
    assert utils.formatear_tiempo(None) == "no disponible"
    with pytest.raises(ValueError):
        utils.formatear_tiempo(-1)


def test_tiempo_en_horas():
    assert utils.calcular_tiempo(800, 800) == 1
    assert utils.calcular_tiempo(400, 800) == 0.5


@pytest.mark.parametrize("distancia, velocidad", [(100, 0), (100, -5), (-1, 800)])
def test_tiempo_en_horas_invalido(distancia, velocidad):
    with pytest.raises(ValueError):
        utils.calcular_tiempo(distancia, velocidad)


def test_segundos_a_horas():
    assert utils.segundos_a_horas(5400) == 1.5


# --- Validaciones de texto y números -----------------------------------------
@pytest.mark.parametrize("texto", ["", "   ", "\t", "a", "1234", "!!"])
def test_validar_texto_lugar_rechaza(texto):
    with pytest.raises(ValueError):
        utils.validar_texto_lugar(texto, "ciudad")


def test_validar_texto_lugar_acepta_y_limpia_espacios():
    assert utils.validar_texto_lugar("  Salt   Lake  City ", "ciudad") == "Salt Lake City"
    assert utils.validar_texto_lugar("São Paulo", "ciudad") == "São Paulo"


def test_validar_texto_lugar_demasiado_largo():
    with pytest.raises(ValueError):
        utils.validar_texto_lugar("a" * 81, "ciudad")


@pytest.mark.parametrize("texto, esperado", [
    ("100", 100), ("12.5", 12.5), ("12,5", 12.5), ("1,234.50", 1234.5), (" 7 ", 7),
])
def test_convertir_numero_valido(texto, esperado):
    assert utils.convertir_numero(texto) == pytest.approx(esperado)


@pytest.mark.parametrize("texto", ["abc", "", "12abc", "nan", "inf", "-inf", "1.2.3"])
def test_convertir_numero_invalido(texto):
    with pytest.raises(ValueError):
        utils.convertir_numero(texto)


def test_normalizar_texto_quita_acentos_y_signos():
    assert utils.normalizar_texto("  Ciudad  de GUATEMALA!! ") == "ciudad de guatemala"
    assert utils.normalizar_texto("España") == "espana"


@pytest.mark.parametrize("texto, esperado", [
    ("1", "Bancos de alimentos"), ("6", "Organizaciones de asistencia"),
    ("refugios", "Refugios"), ("Centros Educativos", "Centros educativos"),
])
def test_resolver_categoria_valida(texto, esperado):
    assert utils.resolver_categoria(texto) == esperado


@pytest.mark.parametrize("texto", ["", "0", "7", "xyz", "  "])
def test_resolver_categoria_invalida(texto):
    with pytest.raises(ValueError):
        utils.resolver_categoria(texto)


# --- Lectura interactiva -----------------------------------------------------
def test_pedir_lugar_repite_hasta_ser_valido(escribir, capsys):
    escribir(["", "   ", "Ogden"])
    assert utils.pedir_lugar("Ciudad: ", "ciudad") == "Ogden"
    assert capsys.readouterr().out.count("[!]") == 2


def test_pedir_unidad_repite_si_es_incorrecta(escribir, capsys):
    escribir(["abc", "", "Millas"])
    assert utils.pedir_unidad() == "millas"
    assert capsys.readouterr().out.count("[!]") == 2


def test_pedir_numero_positivo_rechaza_letras_y_negativos(escribir):
    escribir(["abc", "-5", "0", "25"])
    assert utils.pedir_numero_positivo("n: ") == 25


def test_escribir_cancelar_lanza_operacion_cancelada(escribir):
    escribir(["CANCELAR"])
    with pytest.raises(utils.OperacionCancelada):
        utils.pedir_lugar("Ciudad: ", "ciudad")
