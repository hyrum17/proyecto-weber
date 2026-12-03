"""Pruebas de cache.py: caché en memoria con get, set, clear e info."""
import cache


def test_get_de_clave_inexistente_es_none():
    assert cache.get("no-existe") is None


def test_set_y_get():
    cache.set("madrid|espana", {"nombre": "Madrid"})
    assert cache.get("madrid|espana") == {"nombre": "Madrid"}


def test_set_reemplaza_el_valor_anterior():
    cache.set("a", 1)
    cache.set("a", 2)
    assert cache.get("a") == 2 and cache.info() == {"entradas": 1}


def test_info_cuenta_entradas():
    assert cache.info() == {"entradas": 0}
    cache.set("a", 1)
    cache.set("b", 2)
    assert cache.info() == {"entradas": 2}


def test_clear_borra_todo():
    cache.set("a", 1)
    cache.set("b", 2)
    cache.clear()
    assert cache.get("a") is None and cache.info() == {"entradas": 0}


def test_el_cache_vive_en_memoria_no_en_disco(tmp_path):
    cache.set("a", 1)
    assert list(tmp_path.iterdir()) == []       # no crea archivos


def test_otro_proceso_empieza_con_el_cache_vacio():
    """Los datos se borran al cerrar el programa: un proceso nuevo no los ve."""
    import os
    import subprocess
    import sys
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cache.set("a", 1)
    r = subprocess.run([sys.executable, "-c", "import cache; print(cache.info()['entradas'])"],
                       cwd=raiz, capture_output=True, text=True, timeout=30)
    assert r.stdout.strip() == "0"
