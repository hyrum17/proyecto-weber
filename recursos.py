"""
recursos.py - Búsqueda de recursos comunitarios con datos reales de OpenStreetMap.

Usa la API Overpass para buscar, alrededor del centro de una ciudad, lugares
etiquetados por la comunidad de OpenStreetMap (bancos de alimentos, refugios,
clínicas, escuelas, servicios sociales y ONG). Solo se muestran los datos que
existen en el mapa: NUNCA se inventan nombres, direcciones ni teléfonos.
Si no hay resultados se informa claramente. Los datos pueden estar
incompletos o desactualizados porque dependen de voluntarios.
"""

import api
import config
import utils
from errores import ErrorServicio

RADIO_BUSQUEDA_M = int(config.numero_positivo("RADIO_BUSQUEDA_M", 10000))
MAXIMO_MOSTRAR = 15

# categoría -> lista de pares (etiqueta OSM, valor) que la representan
FILTROS = {
    "Bancos de alimentos": [("amenity", "food_bank"), ("social_facility", "food_bank")],
    "Refugios": [("social_facility", "shelter")],
    "Centros de salud comunitarios": [("amenity", "clinic"), ("healthcare", "centre")],
    "Centros educativos": [("amenity", "school"), ("amenity", "college"),
                           ("amenity", "university")],
    "Servicios sociales": [("amenity", "social_facility"), ("amenity", "community_centre")],
    "Organizaciones de asistencia": [("office", "ngo"), ("office", "charity"),
                                     ("office", "association")],
}

ATRIBUCION = "Datos © colaboradores de OpenStreetMap (licencia ODbL)."


def construir_consulta(categoria, ciudad, radio_m=None):
    """Arma la consulta Overpass QL para una categoría alrededor de una Ciudad."""
    if categoria not in FILTROS:
        raise ValueError("Categoría no válida.")
    radio = int(radio_m or RADIO_BUSQUEDA_M)
    zona = f"(around:{radio},{ciudad.latitud:.6f},{ciudad.longitud:.6f})"
    partes = "\n".join(f'  nwr["{k}"="{v}"]{zona};' for k, v in FILTROS[categoria])
    return f"[out:json][timeout:25];\n(\n{partes}\n);\nout center tags 150;"


def _direccion(etiquetas):
    """Arma la dirección solo con las partes que existen en el mapa."""
    calle = " ".join(p for p in (etiquetas.get("addr:street"),
                                 etiquetas.get("addr:housenumber")) if p)
    partes = [p for p in (calle, etiquetas.get("addr:city"),
                          etiquetas.get("addr:postcode")) if p]
    return ", ".join(partes) if partes else None


def _interpretar(elemento, ciudad):
    """Convierte un elemento Overpass en un dict simple, o None si no tiene nombre."""
    etiquetas = elemento.get("tags") or {}
    nombre = (etiquetas.get("name") or "").strip()
    if not nombre:
        return None
    centro = elemento.get("center") or {}
    lat = elemento.get("lat", centro.get("lat"))
    lon = elemento.get("lon", centro.get("lon"))
    distancia = None
    if isinstance(lat, (int, float)) and isinstance(lon, (int, float)):
        distancia = utils.calcular_distancia(ciudad.latitud, ciudad.longitud, lat, lon)
    return {
        "nombre": nombre,
        "direccion": _direccion(etiquetas),
        "telefono": etiquetas.get("phone") or etiquetas.get("contact:phone"),
        "web": etiquetas.get("website") or etiquetas.get("contact:website"),
        "horario": etiquetas.get("opening_hours"),
        "distancia_km": distancia,
    }


def buscar_recursos(ciudad, categoria):
    """Busca recursos de una categoría cerca del centro de una Ciudad.

    Devuelve: {"resultados": [...ordenados por cercanía], "total": int,
               "sin_nombre": int (lugares sin nombre que se omiten)}.
    Lanza: ValueError, ErrorConexion, TiempoAgotado o ErrorServicio.
    """
    consulta = construir_consulta(categoria, ciudad)
    datos = api.solicitar_json(config.URL_OVERPASS, metodo="POST", datos={"data": consulta},
                               tiempo_max=config.TIEMPO_MAXIMO_OVERPASS_SEG,
                               servicio="el servicio de mapas (OpenStreetMap)")
    if not isinstance(datos, dict) or not isinstance(datos.get("elements"), list):
        raise ErrorServicio("El servicio de mapas devolvió datos inesperados.")
    if not datos["elements"] and "runtime error" in str(datos.get("remark", "")).lower():
        raise ErrorServicio("El servicio de mapas está saturado. Inténtalo más tarde.")

    interpretados = [_interpretar(e, ciudad) for e in datos["elements"]]
    con_nombre = [r for r in interpretados if r]
    con_nombre.sort(key=lambda r: (r["distancia_km"] is None, r["distancia_km"] or 0))
    return {"resultados": con_nombre, "total": len(con_nombre),
            "sin_nombre": len(interpretados) - len(con_nombre)}


def formatear_resultados(ciudad, categoria, info, maximo=MAXIMO_MOSTRAR):
    """Texto listo para imprimir con los recursos encontrados."""
    lineas = [f"Ciudad:     {ciudad.nombre}, {ciudad.pais}",
              f"Categoría:  {categoria}",
              f"Zona:       radio de {RADIO_BUSQUEDA_M // 1000} km alrededor del centro", ""]
    if info["total"] == 0:
        lineas.append("No se encontraron recursos registrados para esta búsqueda.")
        lineas.append("Esto no significa que no existan: el mapa puede estar incompleto.")
        lineas.append("Prueba otra categoría o contacta a los servicios sociales locales.")
    else:
        lineas.append(f"Se encontraron {info['total']} resultado(s). "
                      f"Mostrando {min(maximo, info['total'])}:")
        for n, r in enumerate(info["resultados"][:maximo], start=1):
            lineas.append(f"\n{n}. {r['nombre']}")
            if r["distancia_km"] is not None:
                lineas.append(f"   A {r['distancia_km']:.1f} km del centro de la ciudad")
            for etiqueta, clave in (("Dirección", "direccion"), ("Teléfono", "telefono"),
                                    ("Sitio web", "web"), ("Horario", "horario")):
                lineas.append(f"   {etiqueta}: {r[clave] or 'no registrado'}")
    if info["sin_nombre"]:
        lineas.append(f"\n({info['sin_nombre']} lugar(es) sin nombre registrado no se muestran.)")
    lineas.append(f"\n{ATRIBUCION}")
    lineas.append("Confirma por teléfono o en el sitio web antes de ir: los datos pueden "
                  "estar desactualizados.")
    return "\n".join(lineas)
