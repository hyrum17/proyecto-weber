"""
estadisticas.py - Estadísticas calculadas a partir de las solicitudes reales guardadas.

No inventa datos: todo se calcula leyendo ``data/solicitudes.json`` mediante
solicitudes.py. Funciona sin Internet.
"""

import config
import solicitudes


def calcular(lista=None):
    """Calcula las estadísticas. Si no se pasa una lista, lee las solicitudes guardadas.

    Devuelve un dict con: total, por_categoria, por_estado, pendientes,
    completadas, porcentaje_completadas, ciudades_distintas, primera, ultima.
    """
    if lista is None:
        lista = solicitudes.cargar()

    por_categoria = {nombre: 0 for nombre in config.CATEGORIAS.values()}
    por_estado = {estado: 0 for estado in config.ESTADOS}
    ciudades = set()
    fechas = []
    for s in lista:
        categoria = s.get("categoria", "Sin categoría")
        por_categoria[categoria] = por_categoria.get(categoria, 0) + 1
        estado = s.get("estado", "desconocido")
        por_estado[estado] = por_estado.get(estado, 0) + 1
        if s.get("ciudad") and s.get("pais"):
            ciudades.add((s["ciudad"].strip().lower(), s["pais"].strip().lower()))
        if s.get("fecha_creacion"):
            fechas.append(s["fecha_creacion"])

    total = len(lista)
    completadas = por_estado.get("completada", 0)
    return {
        "total": total,
        "por_categoria": por_categoria,
        "por_estado": por_estado,
        "pendientes": por_estado.get("pendiente", 0),
        "completadas": completadas,
        "porcentaje_completadas": (completadas / total * 100) if total else 0.0,
        "ciudades_distintas": len(ciudades),
        "primera": min(fechas) if fechas else None,
        "ultima": max(fechas) if fechas else None,
    }


def formatear(est):
    """Texto listo para imprimir con el resumen de estadísticas."""
    if est["total"] == 0:
        return ("Todavía no hay solicitudes registradas.\n"
                "Usa la opción 5 del menú para registrar la primera.")
    lineas = [f"Total de solicitudes:   {est['total']}",
              f"Pendientes:             {est['pendientes']}",
              f"Completadas:            {est['completadas']} "
              f"({est['porcentaje_completadas']:.1f} %)",
              "", "POR ESTADO:"]
    lineas += [f"  {estado:<12} {n}" for estado, n in est["por_estado"].items()]
    lineas += ["", "POR CATEGORÍA:"]
    lineas += [f"  {cat:<32} {n}" for cat, n in est["por_categoria"].items()]
    lineas += ["", "RESUMEN GENERAL DE ACTIVIDAD:",
               f"  Ciudades distintas:    {est['ciudades_distintas']}",
               f"  Primera solicitud:     {est['primera']}",
               f"  Última solicitud:      {est['ultima']}"]
    return "\n".join(lineas)
