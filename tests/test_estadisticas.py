"""Pruebas de estadisticas.py: todo se calcula con los registros reales guardados."""
import pytest

import estadisticas
import solicitudes


def crear(alias, categoria, ciudad="Ogden"):
    return solicitudes.registrar(alias, ciudad, "Estados Unidos", categoria,
                                 "Necesito ayuda urgente")


def test_sin_solicitudes():
    est = estadisticas.calcular()
    assert est["total"] == 0 and est["pendientes"] == 0 and est["completadas"] == 0
    assert est["porcentaje_completadas"] == 0.0
    assert est["primera"] is None
    assert "Todavía no hay solicitudes" in estadisticas.formatear(est)


def test_cuenta_totales_categorias_y_estados():
    a = crear("uno1", "1")
    b = crear("dos2", "1")
    c = crear("tres3", "2", ciudad="Layton")
    crear("cuatro4", "6")
    solicitudes.cambiar_estado(a["id"], "completada")
    solicitudes.cambiar_estado(b["id"], "en proceso")
    solicitudes.cambiar_estado(c["id"], "cancelada")

    est = estadisticas.calcular()
    assert est["total"] == 4
    assert est["pendientes"] == 1 and est["completadas"] == 1
    assert est["por_estado"] == {"pendiente": 1, "en proceso": 1, "completada": 1, "cancelada": 1}
    assert est["por_categoria"]["Bancos de alimentos"] == 2
    assert est["por_categoria"]["Refugios"] == 1
    assert est["por_categoria"]["Organizaciones de asistencia"] == 1
    assert est["por_categoria"]["Centros educativos"] == 0
    assert est["porcentaje_completadas"] == pytest.approx(25.0)
    assert est["ciudades_distintas"] == 2
    assert est["primera"] <= est["ultima"]


def test_las_categorias_suman_el_total():
    for i, cat in enumerate("123456123"):
        crear(f"alias{i}", cat)
    est = estadisticas.calcular()
    assert sum(est["por_categoria"].values()) == est["total"] == 9


def test_calcula_desde_una_lista_dada():
    est = estadisticas.calcular([{"categoria": "Refugios", "estado": "pendiente"},
                                 {"categoria": "Otra", "estado": "rara"}])
    assert est["total"] == 2 and est["por_categoria"]["Otra"] == 1 and est["por_estado"]["rara"] == 1


def test_formato_incluye_todo_lo_pedido():
    a = crear("uno1", "3")
    crear("dos2", "4")
    solicitudes.cambiar_estado(a["id"], "completada")
    texto = estadisticas.formatear(estadisticas.calcular())
    for esperado in ("Total de solicitudes:   2", "Pendientes:             1",
                     "Completadas:            1 (50.0 %)", "POR CATEGORÍA", "POR ESTADO",
                     "Centros de salud comunitarios", "RESUMEN GENERAL DE ACTIVIDAD"):
        assert esperado in texto


def test_las_estadisticas_cambian_al_cambiar_los_datos():
    s = crear("uno1", "1")
    assert estadisticas.calcular()["pendientes"] == 1
    solicitudes.cambiar_estado(s["id"], "completada")
    est = estadisticas.calcular()
    assert est["pendientes"] == 0 and est["completadas"] == 1
