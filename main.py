"""
main.py - Programa principal de LocalHelp (Sistema de asistencia comunitaria).

Integrantes: Hyrum y Delside.
Ejecuta TODO desde un único menú:  ``python main.py``

Estructura del menú (cada capa funciona encima de la anterior, sin reemplazarla):
  * NÚCLEO (MVP, Pasos 6 y 7): 1. Calculadora de distancias entre Ciudad y País.
  * EXTENSIONES (Paso 8): 2. Clima  y  3. Conversor de monedas.
  * PROPUESTA LOCALHELP (requiere aprobación de la maestra): 4. Recursos comunitarios,
    5. Registrar solicitud, 6. Consultar solicitudes, 7. Estadísticas.

Privacidad: al usuario solo se le piden CIUDAD y PAÍS (nunca direcciones exactas,
estados ni códigos postales).

Este archivo solo contiene la interacción con el usuario (menús, preguntas y
presentación de resultados). La lógica vive en los demás módulos:
    utils (cálculos y validaciones)   ciudad (clase Ciudad)    api (servicios web)
    cache    clima    divisas    recursos    solicitudes    estadisticas
Después de cada operación (con éxito o con error) se regresa al menú.
"""

import os
import sys
import traceback

import api
import cache
import clima
import config
import divisas
import estadisticas
import recursos
import solicitudes
import utils
from ciudad import Ciudad
from errores import LocalHelpError, RutaNoDisponible

ANCHO = 42
AYUDA_CANCELAR = "(Escribe 'cancelar' en cualquier momento para volver al menú)"


# ---------------------------------------------------------------------------
# Presentación del menú
# ---------------------------------------------------------------------------
def mostrar_bienvenida():
    """Mensaje inicial: qué es el programa y cómo salir de una operación."""
    print("\nLocalHelp calcula distancias entre ciudades, consulta el clima y las monedas,")
    print("busca recursos comunitarios y registra solicitudes de asistencia.")
    print("Solo se piden ciudad y país. Solicitudes y estadísticas funcionan sin Internet.")


def mostrar_menu():
    """Imprime el menú principal."""
    print("\n" + "=" * ANCHO)
    print("BIENVENIDO A LOCALHELP".center(ANCHO))
    print("SISTEMA DE ASISTENCIA COMUNITARIA".center(ANCHO))
    print("=" * ANCHO)
    print()
    print("1. Calcular distancia entre ciudades")
    print("2. Consultar el clima")
    print("3. Conversor de monedas")
    print("4. Buscar recursos comunitarios")
    print("5. Registrar solicitud de asistencia")
    print("6. Consultar solicitudes")
    print("7. Estadísticas del sistema")
    print("8. Salir")
    print()
    print("=" * ANCHO)


# ---------------------------------------------------------------------------
# Piezas reutilizables de interacción
# ---------------------------------------------------------------------------
def pedir_ciudad_existente(etiqueta):
    """Pide ciudad y país, los busca con la API y devuelve un objeto Ciudad.

    Si la ciudad no existe (o no está en ese país) avisa y vuelve a preguntar.
    Los fallos de red salen como ConnectionError (los captura ejecutar_operacion).
    """
    while True:
        nombre = utils.pedir_lugar(f"Ciudad de {etiqueta}: ", f"ciudad de {etiqueta}")
        pais = utils.pedir_lugar(f"País de {etiqueta}: ", f"país de {etiqueta}")
        print("  Consultando coordenadas...")
        datos = api.obtener_coordenadas(nombre, pais)    # dict, o None si no existe
        if datos is None:
            print(f"  [!] No se encontró la ciudad «{nombre}» en «{pais}». "
                  "Revisa la ortografía y que el país corresponda a la ciudad.")
            print("  Inténtalo de nuevo (o escribe 'cancelar').\n")
            continue
        ciudad = Ciudad.from_dict(datos)                 # objeto Ciudad (Paso 7)
        origen_dato = "  (desde el caché)" if datos["desde_cache"] else ""
        print(f"  -> {ciudad}{origen_dato}")
        return ciudad


def pedir_categoria():
    """Muestra las categorías y devuelve el nombre de la elegida."""
    print("\nCategorías:")
    for numero, nombre in config.CATEGORIAS.items():
        print(f"  {numero}. {nombre}")
    return utils.pedir_con_validacion(f"Elige una categoría (1-{len(config.CATEGORIAS)}): ",
                                      utils.resolver_categoria)


# ---------------------------------------------------------------------------
# Opción 1 (NÚCLEO / MVP): distancia entre ciudades
# ---------------------------------------------------------------------------
def tiempo_por_carretera(origen, destino):
    """Texto con el tiempo por carretera (servicio de rutas) y True/False/None según haya ruta.

    Es una línea ADICIONAL al MVP: no reemplaza la estimación con VELOCIDAD_AUTO.
    """
    try:
        ruta = api.obtener_ruta_terrestre(origen, destino)
    except RutaNoDisponible:
        return ("No existe una ruta terrestre entre estos lugares (por ejemplo, los separa un "
                "océano).", False)
    except LocalHelpError as error:
        return (f"no disponible ({error})", None)
    tiempo = utils.formatear_tiempo(utils.segundos_a_horas(ruta["duracion_s"]))
    return (f"{tiempo}  ({utils.formatear_numero(ruta['distancia_km'], 1)} km de ruta real)", True)


def mostrar_resultado_distancia(origen, destino, unidad):
    """Imprime el resumen completo del cálculo de distancia y tiempos."""
    km = origen.distancia_a(destino)                 # Ciudad.distancia_a -> utils.calcular_distancia
    millas = utils.km_a_millas(km)
    marca_km = "   <-- unidad seleccionada" if unidad == "km" else ""
    marca_mi = "   <-- unidad seleccionada" if unidad == "millas" else ""
    tiempo_avion = utils.formatear_tiempo(utils.calcular_tiempo(km, utils.VELOCIDAD_AVION))
    tiempo_auto = utils.formatear_tiempo(utils.calcular_tiempo(km, utils.VELOCIDAD_AUTO))
    carretera, hay_ruta = tiempo_por_carretera(origen, destino)

    print("\n" + "-" * 41)
    print("RESULTADO DEL CÁLCULO")
    print("-" * 41)
    for rotulo, c in (("ORIGEN", origen), ("DESTINO", destino)):
        print(f"\n{rotulo}:")
        print(f"Ciudad: {c.nombre}")
        print(f"País: {c.pais}")
        print(f"Latitud: {c.latitud:.4f}")
        print(f"Longitud: {c.longitud:.4f}")
    print("\nDISTANCIA (en línea recta):")
    print(f"Kilómetros: {utils.formatear_numero(km)} km{marca_km}")
    print(f"Millas: {utils.formatear_numero(millas)} mi{marca_mi}")
    print("\nTIEMPO ESTIMADO:")
    print(f"Avión: {tiempo_avion}   (a {utils.VELOCIDAD_AVION:g} km/h)")
    print(f"Automóvil: {tiempo_auto}   (a {utils.VELOCIDAD_AUTO:g} km/h)")
    print(f"Por carretera (servicio de rutas): {carretera}")
    print("\nNOTA:")
    print("La distancia mostrada es una distancia geográfica en línea recta, no por")
    print("carretera. Los tiempos de avión y automóvil son estimaciones con velocidad")
    print("media constante sobre esa línea recta, no horarios reales. El avión no")
    print("incluye escalas, aeropuertos ni tiempos de espera; el automóvil no incluye")
    print("tráfico, paradas ni fronteras.")
    if hay_ruta is False:
        print("ATENCIÓN: no hay ruta terrestre entre estos lugares, así que el tiempo en")
        print("automóvil es solo referencial: no se puede conducir entre ellos.")
    print("-" * 41)


def opcion_distancia():
    """Opción 1: pide origen, destino y unidad, y muestra distancia y tiempos."""
    utils.titulo("DISTANCIA ENTRE CIUDADES", ANCHO)
    print(AYUDA_CANCELAR)

    print("\n--- ORIGEN ---")
    origen = pedir_ciudad_existente("origen")

    print("\n--- DESTINO ---")
    while True:
        destino = pedir_ciudad_existente("destino")
        if origen == destino or origen.es_mismo_lugar(destino):
            print("  [!] El origen y el destino son el mismo lugar. "
                  "Elige un destino diferente.\n")
            continue
        break

    print()
    unidad = utils.pedir_unidad()
    print("\n  Calculando...")
    mostrar_resultado_distancia(origen, destino, unidad)


# ---------------------------------------------------------------------------
# Opción 2 (Extensión 1): clima
# ---------------------------------------------------------------------------
def opcion_clima():
    """Opción 2 (Extensión 1): clima actual y pronóstico de una ciudad."""
    utils.titulo("CLIMA", ANCHO)
    print(AYUDA_CANCELAR + "\n")
    ciudad = pedir_ciudad_existente("consulta")
    print("  Consultando el clima...")
    datos = clima.obtener_clima(ciudad)
    print("\n" + "-" * 60)
    print(clima.formatear_clima(ciudad, datos))
    print("-" * 60)


# ---------------------------------------------------------------------------
# Opción 3 (Extensión 2): monedas
# ---------------------------------------------------------------------------
def _convertir_monedas():
    print("\nEjemplos de códigos: USD (dólar), GTQ (quetzal), EUR (euro).")
    print("Puedes usar otras monedas; mira la lista en la opción 2 de este submenú.")
    origen = utils.pedir_con_validacion("Moneda de origen: ", divisas.normalizar_codigo)
    destino = utils.pedir_con_validacion("Moneda de destino: ", divisas.normalizar_codigo)
    cantidad = utils.pedir_con_validacion("Cantidad a convertir: ", divisas.validar_cantidad)
    print("  Consultando la tasa de cambio...")
    resultado = divisas.convertir(cantidad, origen, destino)
    print("\n" + "-" * 50)
    print(divisas.formatear_conversion(resultado))
    print("-" * 50)


def _mostrar_monedas():
    print("  Consultando monedas admitidas...")
    codigos = divisas.listar_monedas()
    print(f"\nMonedas admitidas por el proveedor ({len(codigos)}):")
    for inicio in range(0, len(codigos), 10):
        print("  " + "  ".join(codigos[inicio:inicio + 10]))


def opcion_divisas():
    """Opción 3: submenú del conversor de monedas."""
    utils.titulo("CONVERSOR DE MONEDAS", ANCHO)
    print(AYUDA_CANCELAR)
    while True:
        print("\n1. Convertir una cantidad")
        print("2. Ver monedas admitidas")
        print("3. Volver al menú principal")
        elegida = utils.leer("Selecciona una opción: ").strip()
        if elegida == "1":
            return _convertir_monedas()
        if elegida == "2":
            return _mostrar_monedas()
        if elegida == "3":
            return None
        print("  [!] Opción no válida. Elige 1, 2 o 3.")


# ---------------------------------------------------------------------------
# Opción 4 (propuesta LocalHelp): recursos comunitarios
# ---------------------------------------------------------------------------
def opcion_recursos():
    """Opción 4: busca recursos comunitarios reales por ciudad, país y categoría."""
    utils.titulo("RECURSOS COMUNITARIOS", ANCHO)
    print(AYUDA_CANCELAR + "\n")
    ciudad = pedir_ciudad_existente("búsqueda")
    categoria = pedir_categoria()
    print("\n  Buscando en OpenStreetMap (puede tardar unos segundos)...")
    info = recursos.buscar_recursos(ciudad, categoria)
    print("\n" + "-" * 60)
    print(recursos.formatear_resultados(ciudad, categoria, info))
    print("-" * 60)


# ---------------------------------------------------------------------------
# Opción 5 (propuesta LocalHelp): registrar solicitud
# ---------------------------------------------------------------------------
def opcion_registrar():
    """Opción 5: registra una solicitud de asistencia en el archivo JSON."""
    utils.titulo("REGISTRAR SOLICITUD DE ASISTENCIA", ANCHO)
    print(AYUDA_CANCELAR)
    print("\nPrivacidad: usa un alias (no tu nombre real) y no escribas direcciones,")
    print("teléfonos ni correos. Solo se guarda lo que escribas aquí, en tu equipo.\n")

    alias = utils.pedir_con_validacion("Alias (2 a 30 caracteres): ", solicitudes.validar_alias)
    ciudad = utils.pedir_lugar("Ciudad: ", "ciudad")
    pais = utils.pedir_lugar("País: ", "país")
    categoria = pedir_categoria()
    descripcion = utils.pedir_con_validacion("Describe brevemente la necesidad (5 a 300 caracteres): ",
                                             solicitudes.validar_descripcion)

    print("\nResumen de la solicitud:")
    print(f"  Alias: {alias} | Lugar: {ciudad}, {pais} | Categoría: {categoria}")
    print(f"  Necesidad: {descripcion}")
    if not utils.pedir_si_no("¿Guardar esta solicitud? (s/n): "):
        print("\nNo se guardó nada.")
        return
    registro = solicitudes.registrar(alias, ciudad, pais, categoria, descripcion)
    print("\n[OK] Solicitud registrada correctamente.")
    print(f"     Identificador: {registro['id']}  (guárdalo para consultarla después)")


# ---------------------------------------------------------------------------
# Opción 6 (propuesta LocalHelp): consultar solicitudes
# ---------------------------------------------------------------------------
def _imprimir_lista(lista, vacio):
    if not lista:
        print(f"\n{vacio}")
        return
    print(f"\n{len(lista)} solicitud(es):")
    for s in lista:
        print("\n" + "-" * 50)
        print(solicitudes.formatear_solicitud(s))


def _cambiar_estado():
    identificador = utils.leer("Identificador de la solicitud (ej. SOL-1A2B3C4D): ").strip()
    actual = solicitudes.buscar_por_id(identificador)
    if actual is None:
        print(f"\n[!] No existe ninguna solicitud con el identificador «{identificador}».")
        return
    print(f"\nEstado actual: {actual['estado']}")
    for numero, estado in enumerate(config.ESTADOS, start=1):
        print(f"  {numero}. {estado}")
    nuevo = utils.pedir_con_validacion(f"Nuevo estado (1-{len(config.ESTADOS)}): ",
                                       solicitudes.validar_estado)
    actualizado = solicitudes.cambiar_estado(identificador, nuevo)
    print(f"\n[OK] La solicitud {actualizado['id']} ahora está «{actualizado['estado']}».")


def opcion_consultar():
    """Opción 6: submenú para ver, buscar y actualizar solicitudes."""
    utils.titulo("CONSULTAR SOLICITUDES", ANCHO)
    print(AYUDA_CANCELAR)
    while True:
        print("\n1. Ver todas las solicitudes")
        print("2. Ver solicitudes pendientes")
        print("3. Buscar una solicitud por identificador")
        print("4. Cambiar el estado de una solicitud")
        print("5. Volver al menú principal")
        elegida = utils.leer("Selecciona una opción: ").strip()
        if elegida == "1":
            return _imprimir_lista(solicitudes.listar(), "No hay solicitudes registradas.")
        if elegida == "2":
            return _imprimir_lista(solicitudes.pendientes(), "No hay solicitudes pendientes.")
        if elegida == "3":
            identificador = utils.leer("Identificador: ").strip()
            encontrada = solicitudes.buscar_por_id(identificador)
            if encontrada:
                print("\n" + solicitudes.formatear_solicitud(encontrada))
            else:
                print(f"\n[!] No existe ninguna solicitud con el identificador «{identificador}».")
            return None
        if elegida == "4":
            return _cambiar_estado()
        if elegida == "5":
            return None
        print("  [!] Opción no válida. Elige un número del 1 al 5.")


# ---------------------------------------------------------------------------
# Opción 7 (propuesta LocalHelp): estadísticas
# ---------------------------------------------------------------------------
def opcion_estadisticas():
    """Opción 7: estadísticas de las solicitudes guardadas y estado del caché de ciudades."""
    utils.titulo("ESTADÍSTICAS DEL SISTEMA", ANCHO)
    print(estadisticas.formatear(estadisticas.calcular()))
    entradas = cache.info()["entradas"]
    print("\nCACHÉ DE CIUDADES (solo esta sesión):")
    print(f"  Ciudades guardadas: {entradas}  (repetir una búsqueda no gasta Internet)")
    if entradas and utils.pedir_si_no("¿Vaciar el caché ahora? (s/n): "):
        cache.clear()
        print("[OK] Caché vaciado.")


# ---------------------------------------------------------------------------
# Bucle principal
# ---------------------------------------------------------------------------
OPCIONES = {
    "1": opcion_distancia,      # núcleo (MVP)
    "2": opcion_clima,          # extensión 1
    "3": opcion_divisas,        # extensión 2
    "4": opcion_recursos,       # propuesta LocalHelp
    "5": opcion_registrar,
    "6": opcion_consultar,
    "7": opcion_estadisticas,
}


def ejecutar_operacion(funcion):
    """Ejecuta una opción del menú y SIEMPRE devuelve el control al menú.

    Convierte los errores en mensajes claros: el usuario nunca ve una traza técnica.
    """
    try:
        funcion()
    except utils.OperacionCancelada:
        print("\nOperación cancelada. Volviendo al menú.")
    except LocalHelpError as error:
        print(f"\n[Error] {error}")
        print("Puedes intentarlo de nuevo desde el menú.")
    except KeyboardInterrupt:
        print("\n\nOperación interrumpida. Volviendo al menú.")
    except EOFError:
        raise   # no hay más entrada disponible: main() cierra el programa
    except Exception:  # noqa: BLE001 - última red de seguridad
        print("\n[Error] Ocurrió un problema inesperado. Volviendo al menú.")
        if os.environ.get("LOCALHELP_DEBUG"):
            traceback.print_exc()
    for aviso in solicitudes.consumir_avisos():
        print(f"\n[Aviso] {aviso}")


def main():
    """Muestra el menú en bucle hasta que el usuario elige 'Salir'."""
    if hasattr(sys.stdout, "reconfigure"):
        try:   # en Windows la consola puede no usar UTF-8
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass

    mostrar_bienvenida()
    while True:
        mostrar_menu()
        try:
            opcion = input("Selecciona una opción: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n¡Gracias por usar LocalHelp! Hasta pronto.")
            return 0

        if opcion == "8":
            print("\n¡Gracias por usar LocalHelp! Hasta pronto.")
            return 0
        funcion = OPCIONES.get(opcion)
        if funcion is None:
            print("\n[!] Opción no válida. Escribe un número del 1 al 8.")
            continue
        try:
            ejecutar_operacion(funcion)
        except EOFError:
            print("\n\nNo hay más entrada disponible. Cerrando LocalHelp.")
            return 0


if __name__ == "__main__":
    sys.exit(main())
