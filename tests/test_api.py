"""Pruebas de api.py: coordenadas (None / ConnectionError), caché, rutas y errores de red."""
import pytest
import requests

import api
import cache
from ciudad import Ciudad
from errores import ErrorConexion, ErrorServicio, RutaNoDisponible, TiempoAgotado


# --- Búsqueda correcta -------------------------------------------------------
def test_obtener_coordenadas_devuelve_diccionario(red):
    d = api.obtener_coordenadas("Salt Lake City", "Estados Unidos")
    assert d["nombre"] == "Salt Lake City" and d["pais"] == "Estados Unidos"
    assert d["latitud"] == pytest.approx(40.76078)
    assert d["longitud"] == pytest.approx(-111.89105)
    assert d["codigo_pais"] == "US" and d["region"] == "Utah"
    assert d["desde_cache"] is False


def test_el_diccionario_sirve_para_crear_una_ciudad(red):
    c = Ciudad.from_dict(api.obtener_coordenadas("Madrid", "España"))
    assert isinstance(c, Ciudad) and c.nombre == "Madrid"


def test_usa_requests_get_con_timeout_de_10_segundos(red, monkeypatch):
    recibidos = {}
    original = red.get

    def espia(url, params=None, headers=None, timeout=None):
        recibidos["timeout"] = timeout
        return original(url, params=params, headers=headers, timeout=timeout)
    monkeypatch.setattr(requests, "get", espia)
    api.obtener_coordenadas("Madrid", "España")
    assert recibidos["timeout"] == 10


def test_envia_solo_ciudad_y_parametros_esperados(red):
    api.obtener_coordenadas("Madrid", "España")
    servicio, url, params, _ = red.llamadas[0]
    assert params["name"] == "Madrid"          # el país NO viaja: se filtra localmente
    assert params["language"] == "es" and params["format"] == "json"
    assert "open-meteo" in url


@pytest.mark.parametrize("pais", ["estados unidos", "ESTADOS UNIDOS", "  Estados   Unidos ",
                                  "EE.UU.", "USA", "United States", "us"])
def test_acepta_variantes_del_pais(red, pais):
    assert api.obtener_coordenadas("Salt Lake City", pais)["codigo_pais"] == "US"


def test_acepta_acentos_ausentes(red):
    assert api.obtener_coordenadas("madrid", "espana")["pais"] == "España"


def test_misma_ciudad_en_varios_paises_usa_el_pais_indicado(red):
    assert api.obtener_coordenadas("Paris", "Francia")["codigo_pais"] == "FR"
    assert api.obtener_coordenadas("Paris", "Estados Unidos")["codigo_pais"] == "US"


def test_pais_en_ingles_usa_segunda_consulta(red):
    # "Netherlands" no está en la tabla de alias: solo se resuelve pidiendo los
    # nombres de país en inglés a la API (la primera consulta viene en español).
    es = {"name": "Ámsterdam", "latitude": 52.37403, "longitude": 4.88969,
          "country_code": "NL", "country": "Países Bajos", "population": 741636}
    red.geo["amsterdam"] = [es]
    red.geo_en = {"amsterdam": [dict(es, country="Netherlands")]}
    assert api.obtener_coordenadas("Amsterdam", "Netherlands")["codigo_pais"] == "NL"
    assert [p["language"] for _, _, p, _ in red.llamadas_a("geocoding")] == ["es", "en"]


def test_pais_en_espanol_no_necesita_segunda_consulta(red):
    api.obtener_coordenadas("Madrid", "España")
    assert [p["language"] for _, _, p, _ in red.llamadas_a("geocoding")] == ["es"]


# --- La ciudad no existe -> None ----------------------------------------------
def test_ciudad_inexistente_devuelve_none(red):
    assert api.obtener_coordenadas("Xyzabc", "Nolandia") is None


def test_el_pais_no_corresponde_a_la_ciudad_devuelve_none(red):
    assert api.obtener_coordenadas("Madrid", "Guatemala") is None


def test_none_no_se_guarda_en_el_cache(red):
    api.obtener_coordenadas("Xyzabc", "Nolandia")
    assert cache.info() == {"entradas": 0}


# --- Entradas inválidas --------------------------------------------------------
@pytest.mark.parametrize("ciudad, pais", [("", "Chile"), ("   ", "Chile"),
                                          ("Lima", ""), ("Lima", "   "), ("", "")])
def test_campos_vacios_o_con_espacios(red, ciudad, pais):
    with pytest.raises(ValueError):
        api.obtener_coordenadas(ciudad, pais)
    assert red.llamadas == []                       # ni siquiera se consulta la red


def test_coordenadas_invalidas_de_la_api(red):
    red.geo["madrid"] = [dict(red.geo["madrid"][0], latitude=999)]
    with pytest.raises(ErrorServicio):
        api.obtener_coordenadas("Madrid", "España")


def test_resultado_sin_coordenadas(red):
    red.geo["madrid"] = [{"name": "Madrid", "country": "España", "country_code": "ES"}]
    with pytest.raises(ErrorServicio):
        api.obtener_coordenadas("Madrid", "España")


# --- Errores de red -> ConnectionError -----------------------------------------
def test_sin_internet_lanza_connectionerror(red):
    red.error = requests.exceptions.ConnectionError("sin red")
    with pytest.raises(ConnectionError) as info:
        api.obtener_coordenadas("Madrid", "España")
    assert isinstance(info.value, ErrorConexion)
    assert "conexión" in str(info.value).lower()


def test_servicio_no_responde_timeout(red):
    red.error = requests.exceptions.ReadTimeout("lento")
    with pytest.raises(ConnectionError) as info:
        api.obtener_coordenadas("Madrid", "España")
    assert isinstance(info.value, TiempoAgotado)


def test_connect_timeout_cuenta_como_no_responde(red):
    red.error = requests.exceptions.ConnectTimeout("lento")
    with pytest.raises(TiempoAgotado):
        api.obtener_coordenadas("Madrid", "España")


def test_otro_error_de_requests(red):
    red.error = requests.exceptions.InvalidURL("url rara")
    with pytest.raises(ConnectionError):
        api.obtener_coordenadas("Madrid", "España")


@pytest.mark.parametrize("codigo", [400, 404, 500, 503])
def test_servicio_devuelve_error_http(red, codigo):
    red.status["geocoding"] = codigo
    with pytest.raises(ConnectionError) as info:
        api.obtener_coordenadas("Madrid", "España")
    assert isinstance(info.value, ErrorServicio) and str(codigo) in str(info.value)


def test_demasiadas_consultas_429(red):
    red.status["geocoding"] = 429
    with pytest.raises(ErrorServicio) as info:
        api.obtener_coordenadas("Madrid", "España")
    assert "demasiadas" in str(info.value)


def test_respuesta_que_no_es_json(red):
    red.json_invalido.add("geocoding")
    with pytest.raises(ConnectionError):
        api.obtener_coordenadas("Madrid", "España")


def test_los_mensajes_de_error_no_muestran_trazas_tecnicas(red):
    red.error = requests.exceptions.ConnectionError("HTTPSConnectionPool(host='x', port=443)")
    with pytest.raises(ErrorConexion) as info:
        api.obtener_coordenadas("Madrid", "España")
    assert "HTTPSConnectionPool" not in str(info.value)


def test_fallo_de_red_no_se_guarda_en_el_cache(red):
    red.error = requests.exceptions.ConnectionError()
    with pytest.raises(ConnectionError):
        api.obtener_coordenadas("Madrid", "España")
    assert cache.info() == {"entradas": 0}


# --- Caché en memoria (mejora de rendimiento) ---------------------------------
def test_la_primera_busqueda_se_guarda_en_el_cache(red):
    api.obtener_coordenadas("Madrid", "España")
    assert cache.info() == {"entradas": 1}
    assert cache.get("madrid|espana")["nombre"] == "Madrid"


def test_segunda_busqueda_sale_del_cache_sin_red(red):
    api.obtener_coordenadas("Madrid", "España")
    red.error = requests.exceptions.ConnectionError("sin red")      # ahora sin Internet
    d = api.obtener_coordenadas("  MADRID ", "espana")              # misma ciudad, otra escritura
    assert d["nombre"] == "Madrid" and d["desde_cache"] is True
    assert len(red.llamadas_a("geocoding")) == 1


def test_el_cache_no_guarda_la_marca_desde_cache(red):
    api.obtener_coordenadas("Madrid", "España")
    api.obtener_coordenadas("Madrid", "España")
    assert "desde_cache" not in cache.get("madrid|espana")


def test_modificar_el_resultado_no_altera_el_cache(red):
    d = api.obtener_coordenadas("Madrid", "España")
    d["nombre"] = "Otro"
    assert api.obtener_coordenadas("Madrid", "España")["nombre"] == "Madrid"


def test_normalizar_llave():
    assert api.normalizar_llave("  OGDEN ", "Estados   Unídos") == "ogden|estados unidos"


# --- Rutas terrestres ------------------------------------------------------------
@pytest.fixture
def par():
    return (Ciudad("Salt Lake City", "Estados Unidos", 40.76078, -111.89105),
            Ciudad("Ciudad de Guatemala", "Guatemala", 14.64072, -90.51327))


def test_ruta_terrestre_correcta(red, par):
    ruta = api.obtener_ruta_terrestre(*par)
    assert ruta["duracion_s"] == 223200.0
    assert ruta["distancia_km"] == pytest.approx(5400.0)
    url = red.llamadas_a("ruta")[0][1]
    assert "-111.891050,40.760780;-90.513270,14.640720" in url     # formato lon,lat


def test_ruta_inexistente_entre_continentes(red, par):
    red.ruta = {"code": "NoRoute", "message": "Impossible route"}
    with pytest.raises(RutaNoDisponible):
        api.obtener_ruta_terrestre(*par)


def test_ruta_con_respuesta_extraña(red, par):
    red.ruta = {"code": "InvalidQuery"}
    with pytest.raises(ErrorServicio):
        api.obtener_ruta_terrestre(*par)
    red.ruta = {"code": "Ok", "routes": [{"duration": "x"}]}
    with pytest.raises(ErrorServicio):
        api.obtener_ruta_terrestre(*par)


def test_ruta_sin_internet(red, par):
    red.error = requests.exceptions.ConnectionError()
    with pytest.raises(ErrorConexion):
        api.obtener_ruta_terrestre(*par)


def test_ruta_servicio_caido(red, par):
    red.status["ruta"] = 502
    with pytest.raises(ErrorServicio):
        api.obtener_ruta_terrestre(*par)
