"""Pruebas del menú principal (main.py): flujos completos, errores y retorno al menú."""
import json

import pytest
import requests

import cache
import config
import main
import solicitudes
import utils

TITULO_MENU = "BIENVENIDO A LOCALHELP"


@pytest.fixture
def correr(escribir, capsys):
    """correr(["1", ...]) ejecuta main.main() con esas entradas y devuelve (código, salida)."""
    def ejecutar(entradas):
        escribir(entradas)
        codigo = main.main()
        return codigo, capsys.readouterr().out
    return ejecutar


# --- Arranque y menú ---------------------------------------------------------
def test_arranque_bienvenida_y_menu_completo(correr):
    codigo, salida = correr(["8"])
    assert codigo == 0
    assert "BIENVENIDO A LOCALHELP" in salida and "SISTEMA DE ASISTENCIA COMUNITARIA" in salida
    for linea in ("1. Calcular distancia entre ciudades", "2. Consultar el clima",
                  "3. Conversor de monedas", "4. Buscar recursos comunitarios",
                  "5. Registrar solicitud de asistencia", "6. Consultar solicitudes",
                  "7. Estadísticas del sistema", "8. Salir"):
        assert linea in salida
    assert "Hasta pronto" in salida


@pytest.mark.parametrize("entrada", ["abc", "", "   ", "9", "0", "-1", "1.5", "uno", "ocho", "88"])
def test_opcion_inexistente_no_cierra_el_programa(correr, entrada):
    _, salida = correr([entrada, "8"])
    assert "Opción no válida" in salida
    assert salida.count(TITULO_MENU) == 2            # el menú se volvió a mostrar


def test_varias_opciones_invalidas_seguidas(correr):
    _, salida = correr(["x", "y", "z", "8"])
    assert salida.count("Opción no válida") == 3 and salida.count(TITULO_MENU) == 4


def test_las_opciones_aceptan_espacios_alrededor(correr):
    _, salida = correr(["  7  ", "  8 "])
    assert "ESTADÍSTICAS DEL SISTEMA" in salida


# --- Retorno al menú después de CADA operación --------------------------------
ESCENARIOS = {
    "1": ["Salt Lake City", "Estados Unidos", "Ciudad de Guatemala", "Guatemala", "km"],
    "2": ["Madrid", "España"],
    "3": ["1", "USD", "GTQ", "100"],
    "4": ["Honolulu", "Estados Unidos", "1"],
    "5": ["voluntario1", "Ogden", "Estados Unidos", "1", "Necesito alimentos", "s"],
    "6": ["1"],
    "7": [],
}


@pytest.mark.parametrize("opcion", sorted(ESCENARIOS))
def test_regresa_al_menu_tras_operacion_exitosa(correr, red, opcion):
    codigo, salida = correr([opcion, *ESCENARIOS[opcion], "8"])
    assert codigo == 0
    assert salida.count(TITULO_MENU) == 2, "no volvió al menú"
    assert "Hasta pronto" in salida


@pytest.mark.parametrize("opcion", ["1", "2", "3", "4", "5", "6"])
def test_regresa_al_menu_tras_cancelar(correr, red, opcion):
    _, salida = correr([opcion, "cancelar", "8"])
    assert "Operación cancelada" in salida and salida.count(TITULO_MENU) == 2


@pytest.mark.parametrize("opcion", ["1", "2", "3", "4"])
def test_regresa_al_menu_tras_error_de_internet(correr, red, opcion):
    red.error = requests.exceptions.ConnectionError("sin red")
    entradas = {"1": ["Salt Lake City", "Estados Unidos"], "2": ["Madrid", "España"],
                "3": ["1", "USD", "GTQ", "100"], "4": ["Madrid", "España"]}[opcion]
    _, salida = correr([opcion, *entradas, "8"])
    assert "[Error]" in salida and "conexión" in salida.lower()
    assert "Traceback" not in salida and "ConnectionError" not in salida
    assert salida.count(TITULO_MENU) == 2


# --- Opción 1: distancia -----------------------------------------------------
def test_distancia_resumen_completo(correr, red):
    _, salida = correr(["1", "Salt Lake City", "Estados Unidos",
                        "Ciudad de Guatemala", "Guatemala", "km", "8"])
    for esperado in ("RESULTADO DEL CÁLCULO", "ORIGEN:", "DESTINO:", "DISTANCIA (en línea recta):",
                     "TIEMPO ESTIMADO:", "NOTA:",
                     "Ciudad: Salt Lake City", "País: Estados Unidos",
                     "Latitud: 40.7608", "Longitud: -111.8911",
                     "Ciudad: Ciudad de Guatemala", "País: Guatemala",
                     "Latitud: 14.6407", "Longitud: -90.5133",
                     "Kilómetros:", "Millas:", "Avión:", "Automóvil:",
                     "línea recta"):
        assert esperado in salida, esperado


def test_distancia_valores_calculados(correr, red):
    _, salida = correr(["1", "Salt Lake City", "Estados Unidos",
                        "Ciudad de Guatemala", "Guatemala", "km", "8"])
    km = utils.calcular_distancia(40.76078, -111.89105, 14.64072, -90.51327)
    assert f"Kilómetros: {km:,.2f} km" in salida
    assert f"Millas: {km * 0.621371:,.2f} mi" in salida
    avion = utils.formatear_tiempo(km / 800)
    auto = utils.formatear_tiempo(km / 80)
    assert f"Avión: {avion}   (a 800 km/h)" in salida and "Avión: 4 h 27 min" in salida
    assert f"Automóvil: {auto}   (a 80 km/h)" in salida
    assert "Por carretera (servicio de rutas): 62 h 0 min" in salida   # 223 200 s simulados
    assert "5,400.0 km de ruta real" in salida


def test_distancia_el_mvp_funciona_sin_el_servicio_de_rutas(correr, red):
    """Los tiempos del MVP (VELOCIDAD_AVION / VELOCIDAD_AUTO) no dependen de ninguna API de rutas."""
    red.status["ruta"] = 500
    _, salida = correr(["1", "Salt Lake City", "Estados Unidos",
                        "Ciudad de Guatemala", "Guatemala", "km", "8"])
    km = utils.calcular_distancia(40.76078, -111.89105, 14.64072, -90.51327)
    assert f"Avión: {utils.formatear_tiempo(km / 800)}" in salida
    assert f"Automóvil: {utils.formatear_tiempo(km / 80)}" in salida
    assert "Por carretera (servicio de rutas): no disponible" in salida


def test_distancia_destaca_unidad_seleccionada(correr, red):
    _, km_sel = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "KM", "8"])
    assert "km   <-- unidad seleccionada" in km_sel and "mi   <-- unidad" not in km_sel
    _, mi_sel = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "Millas", "8"])
    assert "mi   <-- unidad seleccionada" in mi_sel and "km   <-- unidad" not in mi_sel


def test_distancia_nota_explica_estimaciones(correr, red):
    _, salida = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    assert "distancia geográfica en línea recta" in salida
    assert "incluye escalas, aeropuertos ni tiempos de espera" in salida
    assert "no horarios reales" in salida
    assert "tráfico, paradas ni fronteras" in salida


def test_distancia_usa_objetos_ciudad(correr, red, monkeypatch):
    """La instancia de Ciudad se usa de verdad en el flujo principal."""
    from ciudad import Ciudad
    usadas = []
    original = main.mostrar_resultado_distancia
    monkeypatch.setattr(main, "mostrar_resultado_distancia",
                        lambda o, d, u: (usadas.extend([o, d]), original(o, d, u))[1])
    correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    assert len(usadas) == 2 and all(isinstance(c, Ciudad) for c in usadas)


def test_distancia_campos_vacios_y_espacios_se_vuelven_a_pedir(correr, red):
    _, salida = correr(["1", "", "   ", "Madrid", "", " ", "España",
                        "Honolulu", "\t", "Estados Unidos", "km", "8"])
    assert salida.count("no puede estar vacío") == 5
    assert "RESULTADO DEL CÁLCULO" in salida


@pytest.mark.parametrize("unidad_mala", ["abc", "", "   ", "metros", "5"])
def test_distancia_unidad_incorrecta_se_vuelve_a_pedir(correr, red, unidad_mala):
    _, salida = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos",
                        unidad_mala, "millas", "8"])
    assert "Unidad no válida" in salida and "RESULTADO DEL CÁLCULO" in salida


def test_distancia_origen_y_destino_iguales(correr, red):
    _, salida = correr(["1", "Madrid", "España", "Madrid", "España",
                        "Honolulu", "Estados Unidos", "km", "8"])
    assert "mismo lugar" in salida
    assert "RESULTADO DEL CÁLCULO" in salida          # se recuperó pidiendo otro destino


def test_distancia_mismo_lugar_con_otra_escritura(correr, red):
    _, salida = correr(["1", "Madrid", "España", "  MADRID ", "espana",
                        "cancelar", "8"])
    assert "mismo lugar" in salida and "RESULTADO DEL CÁLCULO" not in salida
    assert salida.count(TITULO_MENU) == 2


def test_distancia_ciudad_inexistente_pide_de_nuevo(correr, red):
    _, salida = correr(["1", "Xyzabc", "Nolandia", "Madrid", "España",
                        "Honolulu", "Estados Unidos", "km", "8"])
    assert "No se encontró la ciudad «Xyzabc» en «Nolandia»" in salida
    assert "RESULTADO DEL CÁLCULO" in salida


def test_distancia_pais_no_corresponde(correr, red):
    _, salida = correr(["1", "Madrid", "Guatemala", "Madrid", "España",
                        "Honolulu", "Estados Unidos", "km", "8"])
    assert "«Madrid» en «Guatemala»" in salida and "RESULTADO DEL CÁLCULO" in salida


def test_distancia_servicio_externo_con_error(correr, red):
    red.status["geocoding"] = 500
    _, salida = correr(["1", "Madrid", "España", "8"])
    assert "[Error]" in salida and "500" in salida and salida.count(TITULO_MENU) == 2


def test_distancia_servicio_externo_sin_respuesta(correr, red):
    red.error = requests.exceptions.ReadTimeout()
    _, salida = correr(["1", "Madrid", "España", "8"])
    assert "no respondió a tiempo" in salida and salida.count(TITULO_MENU) == 2


def test_distancia_sin_ruta_terrestre(correr, red):
    red.ruta = {"code": "NoRoute"}
    _, salida = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    assert "No existe una ruta terrestre entre estos lugares" in salida
    assert "ATENCIÓN: no hay ruta terrestre" in salida and "solo referencial" in salida
    assert "Kilómetros:" in salida and "Avión:" in salida and "Automóvil:" in salida


def test_distancia_servicio_de_rutas_caido_no_impide_el_resto(correr, red):
    red.status["ruta"] = 503
    _, salida = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    assert "Por carretera (servicio de rutas): no disponible" in salida and "Kilómetros:" in salida


def test_distancia_sin_internet_con_ciudades_en_cache(correr, red):
    _, primera = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    assert "(desde el caché)" not in primera
    red.error = requests.exceptions.ConnectionError()
    _, salida = correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    assert salida.count("(desde el caché)") == 2                    # ambas ciudades, sin Internet
    assert "Kilómetros:" in salida and "Avión:" in salida
    assert "Automóvil:" in salida                                   # estimación del MVP
    assert "Por carretera (servicio de rutas): no disponible" in salida   # honesto: no inventa


def test_distancia_muestra_la_ciudad_encontrada(correr, red):
    _, salida = correr(["1", "madrid", "ESPANA", "Honolulu", "Estados Unidos", "km", "8"])
    assert "-> Madrid, España (40.4165, -3.7026)" in salida


def test_distancia_pide_solo_ciudad_y_pais(correr, red):
    preguntas = []
    import builtins
    correr_entradas = ["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"]
    cola = list(correr_entradas)

    def falso(prompt=""):
        preguntas.append(prompt)
        return cola.pop(0)
    original = builtins.input
    builtins.input = falso
    try:
        main.main()
    finally:
        builtins.input = original
    texto = " ".join(preguntas).lower()
    assert "estado" not in texto and "postal" not in texto and "código" not in texto


# --- Opción 4: recursos ------------------------------------------------------
def test_recursos_con_resultados(correr, red):
    red.overpass = {"elements": [
        {"type": "node", "id": 1, "lat": 21.31, "lon": -157.86,
         "tags": {"name": "Banco de Alimentos de Oahu", "phone": "+1 808 555 0100"}}]}
    _, salida = correr(["4", "Honolulu", "Estados Unidos", "1", "8"])
    assert "Banco de Alimentos de Oahu" in salida and "+1 808 555 0100" in salida
    assert "OpenStreetMap" in salida


def test_recursos_sin_resultados(correr, red):
    _, salida = correr(["4", "Honolulu", "Estados Unidos", "2", "8"])
    assert "No se encontraron recursos" in salida


@pytest.mark.parametrize("mala", ["abc", "", "0", "7", "99"])
def test_recursos_categoria_invalida_se_vuelve_a_pedir(correr, red, mala):
    _, salida = correr(["4", "Honolulu", "Estados Unidos", mala, "3", "8"])
    assert "Categoría no válida" in salida and "Categoría:  Centros de salud comunitarios" in salida


# --- Opción 2: clima ---------------------------------------------------------
def test_clima_completo(correr, red):
    _, salida = correr(["2", "Madrid", "España", "8"])
    for esperado in ("Madrid, España", "12.4 °C", "Nublado", "55 %", "9.5 km/h", "PRONÓSTICO"):
        assert esperado in salida


def test_clima_ciudad_inexistente_y_vacios(correr, red):
    _, salida = correr(["2", "", "   ", "Xyzabc", "Nolandia", "Madrid", "España", "8"])
    assert "no puede estar vacío" in salida and "No se encontró la ciudad" in salida
    assert "12.4 °C" in salida


def test_clima_servicio_meteorologico_caido(correr, red):
    red.status["clima"] = 500
    _, salida = correr(["2", "Madrid", "España", "8"])
    assert "[Error]" in salida and salida.count(TITULO_MENU) == 2


# --- Opción 3: divisas -------------------------------------------------------
def test_divisas_conversion(correr, red):
    _, salida = correr(["3", "1", "usd", "gtq", "100", "8"])
    for esperado in ("765.00 GTQ", "1 USD = 7.65 GTQ", "Tue, 01 Dec 2026"):
        assert esperado in salida


def test_divisas_entradas_invalidas_se_vuelven_a_pedir(correr, red):
    _, salida = correr(["3", "1", "", "US", "usd", "123", "eur", "abc", "-5", "0", "", "50", "8"])
    assert salida.count("[!]") >= 7
    assert "46.00 EUR" in salida


def test_divisas_cantidad_negativa(correr, red):
    _, salida = correr(["3", "1", "USD", "EUR", "-10", "10", "8"])
    assert "mayor que cero" in salida and "9.20 EUR" in salida


def test_divisas_moneda_no_admitida(correr, red):
    _, salida = correr(["3", "1", "USD", "QQQ", "10", "8"])
    assert "no está admitida" in salida and salida.count(TITULO_MENU) == 2


def test_divisas_lista_de_monedas(correr, red):
    _, salida = correr(["3", "2", "8"])
    assert "EUR  GTQ  MXN  USD" in salida


def test_divisas_submenu_opcion_invalida_y_volver(correr, red):
    _, salida = correr(["3", "abc", "9", "3", "8"])
    assert salida.count("Opción no válida. Elige 1, 2 o 3") == 2
    assert salida.count(TITULO_MENU) == 2


# --- Opción 5: registrar -----------------------------------------------------
def test_registrar_solicitud_guarda_en_json(correr):
    _, salida = correr(["5", "voluntario1", "Ogden", "Estados Unidos", "2",
                        "Necesito refugio por dos noches", "s", "8"])
    assert "Solicitud registrada correctamente" in salida
    guardadas = json.load(open(config.RUTA_SOLICITUDES, encoding="utf-8"))
    assert len(guardadas) == 1 and guardadas[0]["categoria"] == "Refugios"
    assert guardadas[0]["id"] in salida


def test_registrar_valida_cada_campo(correr):
    _, salida = correr(["5", "", "a", "juan@correo.com", "voluntario1",
                        "", " ", "Ogden", "", "Estados Unidos",
                        "x", "7", "1",
                        "hola", "Llámame al 801 555 0100", "Necesito alimentos",
                        "quizás", "s", "8"])
    assert salida.count("[!]") >= 10
    assert len(solicitudes.cargar()) == 1


def test_registrar_si_el_usuario_no_confirma_no_guarda(correr):
    _, salida = correr(["5", "voluntario1", "Ogden", "Estados Unidos", "1",
                        "Necesito alimentos", "n", "8"])
    assert "No se guardó nada" in salida and solicitudes.cargar() == []


def test_registrar_funciona_sin_internet(correr, red):
    red.error = requests.exceptions.ConnectionError()
    _, salida = correr(["5", "voluntario1", "Ogden", "Estados Unidos", "1",
                        "Necesito alimentos", "s", "8"])
    assert "Solicitud registrada correctamente" in salida


# --- Opción 6: consultar -----------------------------------------------------
def crear_solicitud(alias="voluntario1"):
    return solicitudes.registrar(alias, "Ogden", "Estados Unidos", "1", "Necesito alimentos")


def test_consultar_sin_solicitudes(correr):
    _, salida = correr(["6", "1", "8"])
    assert "No hay solicitudes registradas" in salida


def test_consultar_todas_y_pendientes(correr):
    a, b = crear_solicitud("uno1"), crear_solicitud("dos2")
    solicitudes.cambiar_estado(b["id"], "completada")
    _, todas = correr(["6", "1", "8"])
    assert a["id"] in todas and b["id"] in todas
    _, pend = correr(["6", "2", "8"])
    assert a["id"] in pend and b["id"] not in pend


def test_consultar_sin_pendientes(correr):
    s = crear_solicitud()
    solicitudes.cambiar_estado(s["id"], "completada")
    _, salida = correr(["6", "2", "8"])
    assert "No hay solicitudes pendientes" in salida


def test_buscar_por_id(correr):
    s = crear_solicitud()
    _, salida = correr(["6", "3", s["id"].lower(), "8"])
    assert s["id"] in salida and "voluntario1" in salida
    _, inexistente = correr(["6", "3", "SOL-NOEXISTE", "8"])
    assert "No existe ninguna solicitud" in inexistente


def test_cambiar_estado_desde_el_menu(correr):
    s = crear_solicitud()
    _, salida = correr(["6", "4", s["id"], "abc", "9", "3", "8"])
    assert "ahora está «completada»" in salida and "Estado no válido" in salida
    assert solicitudes.buscar_por_id(s["id"])["estado"] == "completada"


def test_cambiar_estado_id_inexistente(correr):
    _, salida = correr(["6", "4", "SOL-NADA", "8"])
    assert "No existe ninguna solicitud" in salida and salida.count(TITULO_MENU) == 2


def test_consultar_submenu_opcion_invalida_y_volver(correr):
    _, salida = correr(["6", "x", "0", "5", "8"])
    assert salida.count("Opción no válida. Elige un número del 1 al 5") == 2
    assert salida.count(TITULO_MENU) == 2


def test_consultar_funciona_sin_internet(correr, red):
    crear_solicitud()
    red.error = requests.exceptions.ConnectionError()
    _, salida = correr(["6", "1", "8"])
    assert "voluntario1" in salida


# --- Opción 7: estadísticas --------------------------------------------------
def test_estadisticas_con_datos_reales(correr, red):
    a = crear_solicitud("uno1")
    crear_solicitud("dos2")
    solicitudes.cambiar_estado(a["id"], "completada")
    red.error = requests.exceptions.ConnectionError()               # también sin Internet
    _, salida = correr(["7", "8"])
    assert "Total de solicitudes:   2" in salida and "Pendientes:             1" in salida
    assert "Completadas:            1" in salida and "Bancos de alimentos" in salida


def test_estadisticas_muestra_el_cache_vacio_sin_preguntar(correr):
    _, salida = correr(["7", "8"])
    assert "Ciudades guardadas: 0" in salida and "¿Vaciar el caché" not in salida


def test_estadisticas_con_cache_permite_vaciarlo(correr, red):
    correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    assert cache.info() == {"entradas": 2}
    _, salida = correr(["7", "s", "8"])
    assert "Ciudades guardadas: 2" in salida and "Caché vaciado" in salida
    assert cache.info() == {"entradas": 0}


def test_estadisticas_con_cache_permite_conservarlo(correr, red):
    correr(["1", "Madrid", "España", "Honolulu", "Estados Unidos", "km", "8"])
    _, salida = correr(["7", "n", "8"])
    assert "Caché vaciado" not in salida and cache.info() == {"entradas": 2}


def test_estadisticas_sin_datos(correr):
    _, salida = correr(["7", "8"])
    assert "Todavía no hay solicitudes" in salida


# --- Robustez general --------------------------------------------------------
def test_error_inesperado_no_cierra_ni_muestra_traza(correr, monkeypatch):
    monkeypatch.setitem(main.OPCIONES, "1", lambda: 1 / 0)
    codigo, salida = correr(["1", "8"])
    assert codigo == 0
    assert "problema inesperado" in salida and "Traceback" not in salida
    assert "ZeroDivisionError" not in salida and salida.count(TITULO_MENU) == 2


def test_ctrl_c_dentro_de_una_operacion_vuelve_al_menu(correr, monkeypatch):
    def interrumpe():
        raise KeyboardInterrupt
    monkeypatch.setitem(main.OPCIONES, "3", interrumpe)
    _, salida = correr(["3", "8"])
    assert "interrumpida" in salida and salida.count(TITULO_MENU) == 2


def test_sin_mas_entradas_cierra_ordenadamente(correr):
    codigo, salida = correr([])                          # EOF en el menú
    assert codigo == 0 and "Hasta pronto" in salida


def test_sin_mas_entradas_en_medio_de_una_operacion(correr):
    codigo, salida = correr(["1", "Madrid"])             # EOF dentro de la opción 1
    assert codigo == 0 and "Cerrando LocalHelp" in salida and "Traceback" not in salida


def test_aviso_de_archivo_danado_se_muestra_y_el_programa_sigue(correr):
    with open(config.RUTA_SOLICITUDES, "w", encoding="utf-8") as f:
        f.write("{roto")
    _, salida = correr(["6", "1", "8"])
    assert "[Aviso]" in salida and "dañado" in salida and salida.count(TITULO_MENU) == 2


def test_todas_las_opciones_del_menu_estan_conectadas():
    assert set(main.OPCIONES) == {"1", "2", "3", "4", "5", "6", "7"}
    assert all(callable(f) for f in main.OPCIONES.values())
