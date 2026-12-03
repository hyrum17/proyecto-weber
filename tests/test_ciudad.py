"""Pruebas de la clase Ciudad."""
import pytest

from ciudad import Ciudad


@pytest.fixture
def slc():
    return Ciudad("Salt Lake City", "Estados Unidos", 40.76078, -111.89105, "us", "Utah")


@pytest.fixture
def gua():
    return Ciudad("Ciudad de Guatemala", "Guatemala", 14.64072, -90.51327, "GT")


def test_crear_ciudad_valida(slc):
    assert slc.nombre == "Salt Lake City"
    assert slc.pais == "Estados Unidos"
    assert slc.latitud == pytest.approx(40.76078)
    assert slc.codigo_pais == "US"          # se guarda en mayúsculas
    assert slc.region == "Utah"


def test_limpia_espacios_sobrantes():
    c = Ciudad("  Santa   Cruz ", " Bolivia ", 0, 0)
    assert (c.nombre, c.pais) == ("Santa Cruz", "Bolivia")


def test_acepta_coordenadas_como_texto_numerico():
    assert Ciudad("A", "B", "10.5", "-20").latitud == 10.5


@pytest.mark.parametrize("nombre, pais", [("", "Chile"), ("   ", "Chile"), ("Lima", ""),
                                          (None, "Peru"), ("Lima", None), (123, "Peru")])
def test_rechaza_nombre_o_pais_invalido(nombre, pais):
    with pytest.raises(ValueError):
        Ciudad(nombre, pais, 0, 0)


@pytest.mark.parametrize("lat, lon", [
    (91, 0), (-90.1, 0), (0, 181), (0, -180.5),        # fuera de rango
    ("abc", 0), (0, "xyz"), (None, 0), (0, None),      # no numéricos
    (float("nan"), 0), (0, float("inf")), (True, 0),   # valores no finitos o bool
])
def test_rechaza_coordenadas_invalidas(lat, lon):
    with pytest.raises(ValueError):
        Ciudad("X", "Y", lat, lon)


def test_acepta_limites_exactos():
    Ciudad("Polo", "N", 90, 180)
    Ciudad("Polo", "S", -90, -180)


def test_distancia_a_devuelve_km_usando_utils(slc, gua, monkeypatch):
    km = slc.distancia_a(gua)
    assert 3560 < km < 3570
    import utils
    llamadas = []
    original = utils.calcular_distancia
    monkeypatch.setattr(utils, "calcular_distancia",
                        lambda *a: (llamadas.append(a), original(*a))[1])
    assert slc.distancia_a(gua) == pytest.approx(km)
    assert llamadas == [(slc.latitud, slc.longitud, gua.latitud, gua.longitud)]


def test_distancia_es_simetrica_y_cero_consigo_misma(slc, gua):
    assert slc.distancia_a(gua) == pytest.approx(gua.distancia_a(slc))
    assert slc.distancia_a(slc) == 0


def test_es_mismo_lugar(slc, gua):
    cerca = Ciudad("Salt Lake", "Estados Unidos", 40.7608, -111.8910)
    assert slc.es_mismo_lugar(cerca) is True
    assert slc.es_mismo_lugar(gua) is False


def test_comparar_con_algo_que_no_es_ciudad_lanza_typeerror(slc):
    with pytest.raises(TypeError):
        slc.distancia_a("Madrid")
    with pytest.raises(TypeError):
        slc.es_mismo_lugar(None)


def test_igualdad_y_hash(slc):
    copia = Ciudad("salt lake city", "estados unidos", 40.76078, -111.89105)
    assert slc == copia and hash(slc) == hash(copia)
    assert slc != Ciudad("Salt Lake City", "Estados Unidos", 41.0, -111.89105)
    assert (slc == "texto") is False


def test_to_dict_y_from_dict_son_inversos(slc):
    assert Ciudad.from_dict(slc.to_dict()) == slc


def test_from_dict_incompleto_o_invalido():
    with pytest.raises(ValueError):
        Ciudad.from_dict([])
    with pytest.raises(ValueError):
        Ciudad.from_dict({"nombre": "Lima"})
    with pytest.raises(ValueError):
        Ciudad.from_dict(None)
    with pytest.raises(ValueError):
        Ciudad.from_dict({"nombre": "Lima", "pais": "Peru", "latitud": 500, "longitud": 0})


def test_str_y_repr(slc):
    assert str(slc) == "Salt Lake City, Estados Unidos (40.7608, -111.8911)"
    assert "Salt Lake City" in repr(slc)
