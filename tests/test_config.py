"""Pruebas de config.py y de las constantes de velocidad (sin claves en el código)."""
import os
import subprocess
import sys

import pytest

import config

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ejecutar_con_entorno(codigo, **entorno):
    """Corre Python en un proceso nuevo con variables de entorno (importa config/utils desde cero)."""
    env = {k: v for k, v in os.environ.items()
           if k not in ("VELOCIDAD_AVION_KMH", "VELOCIDAD_AUTO_KMH", "TIEMPO_MAXIMO_SEG")}
    env.update(entorno)
    r = subprocess.run([sys.executable, "-c", codigo], cwd=RAIZ, env=env,
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def test_velocidades_por_defecto():
    salida = ejecutar_con_entorno("import utils; print(utils.VELOCIDAD_AVION, utils.VELOCIDAD_AUTO)")
    assert salida == "800.0 80.0"


def test_velocidades_configurables_desde_el_entorno():
    salida = ejecutar_con_entorno("import utils; print(utils.VELOCIDAD_AVION, utils.VELOCIDAD_AUTO)",
                                  VELOCIDAD_AVION_KMH="900", VELOCIDAD_AUTO_KMH="100")
    assert salida == "900.0 100.0"


@pytest.mark.parametrize("valor", ["abc", "-5", "0", "", "nan"])
def test_velocidad_invalida_usa_el_valor_por_defecto(valor):
    salida = ejecutar_con_entorno("import utils; print(utils.VELOCIDAD_AVION)",
                                  VELOCIDAD_AVION_KMH=valor)
    assert float(salida) > 0 and salida != "nan"


def test_numero_positivo(monkeypatch):
    monkeypatch.setenv("PRUEBA_NUM", "12.5")
    assert config.numero_positivo("PRUEBA_NUM", 1.0) == 12.5
    monkeypatch.setenv("PRUEBA_NUM", "-3")
    assert config.numero_positivo("PRUEBA_NUM", 1.0) == 1.0
    monkeypatch.delenv("PRUEBA_NUM")
    assert config.numero_positivo("PRUEBA_NUM", 7.0) == 7.0


def test_carpeta_de_datos_configurable_desde_el_entorno(tmp_path):
    salida = ejecutar_con_entorno("import config; print(config.RUTA_SOLICITUDES)",
                                  LOCALHELP_DATA_DIR=str(tmp_path))
    assert salida == str(tmp_path / "solicitudes.json")


def test_tiempo_maximo_por_defecto_es_10_segundos():
    assert ejecutar_con_entorno("import config; print(config.TIEMPO_MAXIMO_SEG)") == "10.0"


def test_lee_archivo_env_sin_pisar_variables_existentes(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text('# comentario\nPRUEBA_UNO="valor uno"\nPRUEBA_DOS=dos\n'
                   "linea sin igual\nPRUEBA_TRES=tres\n", encoding="utf-8")
    monkeypatch.delenv("PRUEBA_UNO", raising=False)
    monkeypatch.delenv("PRUEBA_DOS", raising=False)
    monkeypatch.setenv("PRUEBA_TRES", "del-entorno")
    config._cargar_env(str(env))
    assert os.environ["PRUEBA_UNO"] == "valor uno" and os.environ["PRUEBA_DOS"] == "dos"
    assert os.environ["PRUEBA_TRES"] == "del-entorno"
    monkeypatch.delenv("PRUEBA_UNO")
    monkeypatch.delenv("PRUEBA_DOS")


def test_archivo_env_inexistente_no_falla(tmp_path):
    config._cargar_env(str(tmp_path / "no_existe.env"))


def test_categorias_y_estados_definidos():
    assert len(config.CATEGORIAS) == 6 and "pendiente" in config.ESTADOS
    assert "completada" in config.ESTADOS
