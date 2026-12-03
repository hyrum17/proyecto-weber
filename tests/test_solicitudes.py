"""Pruebas de solicitudes.py: registro, validaciones y persistencia en JSON."""
import json
import os
import subprocess
import sys

import pytest

import config
import solicitudes

DATOS = dict(alias="voluntario1", ciudad="Ogden", pais="Estados Unidos",
             categoria="2", descripcion="Necesito refugio por dos noches")


def registrar(**cambios):
    return solicitudes.registrar(**{**DATOS, **cambios})


# --- Registro ----------------------------------------------------------------
def test_registrar_devuelve_registro_completo():
    s = registrar()
    assert s["id"].startswith("SOL-") and len(s["id"]) == 12
    assert s["estado"] == "pendiente"
    assert s["categoria"] == "Refugios"
    assert s["fecha_creacion"] == s["fecha_actualizacion"]


def test_ids_unicos():
    ids = {registrar(alias=f"alias{i}")["id"] for i in range(200)}
    assert len(ids) == 200


def test_generar_id_evita_colisiones(monkeypatch):
    import uuid
    valores = iter(["a" * 32, "a" * 32, "b" * 32])
    monkeypatch.setattr(uuid, "uuid4", lambda: type("U", (), {"hex": next(valores)})())
    assert solicitudes.generar_id([{"id": "SOL-AAAAAAAA"}]) == "SOL-BBBBBBBB"


def test_categoria_por_numero_o_nombre():
    assert registrar(categoria="1")["categoria"] == "Bancos de alimentos"
    assert registrar(categoria="Servicios sociales")["categoria"] == "Servicios sociales"


# --- Persistencia ------------------------------------------------------------
def test_los_datos_se_guardan_en_el_archivo_json():
    s = registrar()
    with open(config.RUTA_SOLICITUDES, encoding="utf-8") as f:
        contenido = json.load(f)
    assert contenido == [s]


def test_persisten_tras_cerrar_el_programa(tmp_path):
    """Un proceso Python registra y termina; otro proceso distinto lee los mismos datos."""
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    entorno = {**os.environ, "LOCALHELP_DATA_DIR": str(tmp_path)}

    def ejecutar(codigo):
        r = subprocess.run([sys.executable, "-c", codigo], cwd=raiz, env=entorno,
                           capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    id_creado = ejecutar("import solicitudes as s; "
                         "print(s.registrar('persistente', 'Ogden', 'Estados Unidos', '1', "
                         "'Necesito alimentos esta semana')['id'])")
    leido = ejecutar("import solicitudes as s; print(','.join(x['id'] for x in s.listar()))")
    assert leido == id_creado


def test_acentos_y_enes_se_guardan_legibles():
    registrar(ciudad="Bogotá", descripcion="Necesito ayuda para mis niños")
    with open(config.RUTA_SOLICITUDES, encoding="utf-8") as f:
        texto = f.read()
    assert "Bogotá" in texto and "niños" in texto and "\\u" not in texto


def test_sin_archivo_la_lista_esta_vacia():
    assert solicitudes.cargar() == [] and solicitudes.listar() == []


def test_archivo_vacio():
    open(config.RUTA_SOLICITUDES, "w").close()
    assert solicitudes.cargar() == []


def test_archivo_danado_se_respalda_y_avisa():
    with open(config.RUTA_SOLICITUDES, "w", encoding="utf-8") as f:
        f.write("[{ esto no es json")
    assert solicitudes.cargar() == []
    avisos = solicitudes.consumir_avisos()
    assert len(avisos) == 1 and "dañado" in avisos[0]
    assert solicitudes.consumir_avisos() == []                      # solo se avisa una vez
    respaldos = [n for n in os.listdir(os.path.dirname(config.RUTA_SOLICITUDES)) if "danado" in n]
    assert len(respaldos) == 1                                       # no se pierde el original
    assert registrar()["id"]                                         # y se puede seguir usando


def test_archivo_con_formato_inesperado():
    with open(config.RUTA_SOLICITUDES, "w", encoding="utf-8") as f:
        json.dump({"no": "una lista"}, f)
    assert solicitudes.cargar() == []
    solicitudes.consumir_avisos()


def test_error_de_disco_se_convierte_en_mensaje(monkeypatch):
    def falla(*a, **k):
        raise OSError("disco lleno")
    monkeypatch.setattr(os, "replace", falla)
    with pytest.raises(solicitudes.ErrorAlmacenamiento):
        registrar()


def test_no_queda_archivo_temporal():
    registrar()
    assert not [n for n in os.listdir(os.path.dirname(config.RUTA_SOLICITUDES)) if n.endswith(".tmp")]


# --- Validaciones ------------------------------------------------------------
@pytest.mark.parametrize("campo, valor", [
    ("alias", ""), ("alias", "   "), ("alias", "a"), ("alias", "x" * 31),
    ("alias", "juan@correo.com"), ("alias", "801-555-0100"),
    ("ciudad", ""), ("ciudad", "   "), ("ciudad", "123"),
    ("pais", ""), ("pais", " "),
    ("categoria", ""), ("categoria", "0"), ("categoria", "9"), ("categoria", "xyz"),
    ("descripcion", ""), ("descripcion", "   "), ("descripcion", "hola"),
    ("descripcion", "x" * 301),
    ("descripcion", "Llámame al 801 555 0100 por favor"),
    ("descripcion", "Escríbeme a maria@correo.org gracias"),
])
def test_validaciones_rechazan_y_no_guardan(campo, valor):
    with pytest.raises(ValueError):
        registrar(**{campo: valor})
    assert solicitudes.cargar() == []


def test_numeros_normales_en_la_descripcion_si_se_permiten():
    assert registrar(descripcion="Somos 4 personas y necesitamos 2 camas")["id"]


# --- Estados y consultas -----------------------------------------------------
def test_cambiar_estado_persiste():
    s = registrar()
    actualizada = solicitudes.cambiar_estado(s["id"].lower(), "Completada")   # id sin importar mayúsculas
    assert actualizada["estado"] == "completada"
    assert solicitudes.buscar_por_id(s["id"])["estado"] == "completada"


def test_cambiar_estado_por_numero():
    s = registrar()
    assert solicitudes.cambiar_estado(s["id"], "2")["estado"] == "en proceso"


@pytest.mark.parametrize("estado", ["", "abc", "9", "0", "terminado"])
def test_estado_invalido(estado):
    s = registrar()
    with pytest.raises(ValueError):
        solicitudes.cambiar_estado(s["id"], estado)
    assert solicitudes.buscar_por_id(s["id"])["estado"] == "pendiente"


def test_cambiar_estado_de_id_inexistente():
    registrar()
    with pytest.raises(ValueError) as info:
        solicitudes.cambiar_estado("SOL-NOEXISTE", "completada")
    assert "SOL-NOEXISTE" in str(info.value)


def test_pendientes_y_filtro_por_estado():
    a, b, c = registrar(alias="uno1"), registrar(alias="dos2"), registrar(alias="tres3")
    solicitudes.cambiar_estado(b["id"], "completada")
    solicitudes.cambiar_estado(c["id"], "cancelada")
    assert [s["id"] for s in solicitudes.pendientes()] == [a["id"]]
    assert [s["id"] for s in solicitudes.listar("completada")] == [b["id"]]
    assert len(solicitudes.listar()) == 3


def test_listar_de_mas_reciente_a_mas_antigua(monkeypatch):
    fechas = iter(["2026-01-01T10:00:00", "2026-03-01T10:00:00", "2026-02-01T10:00:00"])
    monkeypatch.setattr(solicitudes, "_ahora", lambda: next(fechas))
    ids = [registrar(alias=f"alias{i}")["id"] for i in range(3)]
    assert [s["id"] for s in solicitudes.listar()] == [ids[1], ids[2], ids[0]]


def test_buscar_por_id_inexistente():
    assert solicitudes.buscar_por_id("SOL-XXXX") is None


def test_formatear_solicitud():
    texto = solicitudes.formatear_solicitud(registrar())
    for esperado in ("SOL-", "voluntario1", "Ogden, Estados Unidos", "Refugios",
                     "Necesito refugio", "pendiente"):
        assert esperado in texto
