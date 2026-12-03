# Pseudocódigo de LocalHelp

Describe el algoritmo del programa. Los nombres coinciden con las funciones reales del código.

## 1. Programa principal (`main.py`)

```
INICIO
  MOSTRAR bienvenida
  REPETIR
    MOSTRAR menú (opciones 1 a 8)
    LEER opción (sin espacios sobrantes)

    SI no hay más entrada (EOF) o el usuario pulsa Ctrl+C en el menú
        MOSTRAR despedida; TERMINAR
    SI opción = "8"
        MOSTRAR despedida; TERMINAR
    SI opción NO está entre "1" y "7"
        MOSTRAR "Opción no válida (escribe un número del 1 al 8)"
        VOLVER al inicio del ciclo            // el programa NO se cierra

    ejecutar_operacion(función de la opción)
  FIN REPETIR
FIN

FUNCIÓN ejecutar_operacion(función)
  INTENTAR
    función()
  CAPTURAR OperacionCancelada  → MOSTRAR "Operación cancelada"
  CAPTURAR LocalHelpError      → MOSTRAR "[Error] " + mensaje claro      // incluye los ConnectionError propios
  CAPTURAR Ctrl+C              → MOSTRAR "Operación interrumpida"
  CAPTURAR EOF                 → dejar que main cierre ordenadamente
  CAPTURAR cualquier otra      → MOSTRAR "Ocurrió un problema inesperado"   // sin traza técnica
  // en todos los casos el control regresa al menú
FIN FUNCIÓN
```

Opciones: **1** distancia (núcleo MVP) · **2** clima (extensión 1) · **3** monedas (extensión 2) ·
**4** recursos, **5** registrar, **6** consultar, **7** estadísticas (propuesta LocalHelp).

## 2. Lectura validada de datos (`utils.py`)

```
FUNCIÓN pedir_con_validacion(pregunta, validador)
  REPETIR
    texto ← LEER(pregunta)
    SI texto (sin espacios, en minúsculas) = "cancelar"  → lanzar OperacionCancelada
    INTENTAR  DEVOLVER validador(texto)
    CAPTURAR ValueError(mensaje) → MOSTRAR "[!] " + mensaje
  FIN REPETIR

validar_texto_lugar(texto):   // ciudad o país
  limpio ← texto sin espacios repetidos
  SI limpio vacío (o solo espacios)  → error "no puede estar vacío"
  SI longitud < 2 o > 80             → error
  SI no contiene ninguna letra       → error
  DEVOLVER limpio

normalizar_unidad(texto):  SI texto ∈ {km, kilómetros, ...} → "km"
                           SI texto ∈ {mi, millas, ...}     → "millas"
                           SI NO → error "Unidad no válida"
```

## 3. Opción 1 — Distancia entre ciudades (NÚCLEO / MVP)

```
CONSTANTES (utils.py):  VELOCIDAD_AVION = 800 km/h;  VELOCIDAD_AUTO = 80 km/h;  KM_A_MILLAS = 0.621371

FUNCIÓN opcion_distancia()
  origen ← pedir_ciudad_existente("origen")                 // objeto Ciudad
  REPETIR
    destino ← pedir_ciudad_existente("destino")
    SI origen = destino  O  origen.es_mismo_lugar(destino)
        MOSTRAR "El origen y el destino son el mismo lugar"; CONTINUAR
    SALIR del ciclo
  unidad ← pedir_unidad()                                   // km | millas, repite si es inválida
  mostrar_resultado_distancia(origen, destino, unidad)
FIN FUNCIÓN

FUNCIÓN pedir_ciudad_existente(etiqueta)                    // devuelve un objeto Ciudad
  REPETIR
    nombre ← pedir_lugar("Ciudad de " + etiqueta)
    pais   ← pedir_lugar("País de " + etiqueta)             // SOLO ciudad y país
    datos  ← api.obtener_coordenadas(nombre, pais)          // dict o None
    SI datos es None
        MOSTRAR "No se encontró la ciudad X en Y"; repetir preguntas
    SI NO
        ciudad ← Ciudad.from_dict(datos)
        MOSTRAR ciudad (y "(desde el caché)" si datos.desde_cache)
        DEVOLVER ciudad
    // ErrorConexion, TiempoAgotado, ErrorServicio (ConnectionError) salen hacia ejecutar_operacion
FIN FUNCIÓN

FUNCIÓN mostrar_resultado_distancia(origen, destino, unidad)
  km      ← origen.distancia_a(destino)                     // Ciudad → utils.calcular_distancia (Haversine)
  millas  ← km × 0.621371
  avion   ← formatear_tiempo( calcular_tiempo(km, VELOCIDAD_AVION) )
  auto    ← formatear_tiempo( calcular_tiempo(km, VELOCIDAD_AUTO) )
  carretera ← tiempo_por_carretera(origen, destino)          // línea ADICIONAL (OSRM)
  MOSTRAR "RESULTADO DEL CÁLCULO"
  MOSTRAR origen y destino: ciudad, país, latitud, longitud
  MOSTRAR km y millas (marcando la unidad elegida)
  MOSTRAR tiempos: avión, automóvil, por carretera
  MOSTRAR NOTA: línea recta; estimaciones, no horarios; avión sin escalas/aeropuertos/esperas;
                auto sin tráfico/paradas/fronteras
  SI el servicio de rutas dice que NO hay ruta terrestre
      MOSTRAR ATENCIÓN: el tiempo en automóvil es solo referencial
FIN FUNCIÓN

FUNCIÓN tiempo_por_carretera(origen, destino)
  INTENTAR  ruta ← api.obtener_ruta_terrestre(origen, destino)
  CAPTURAR RutaNoDisponible → DEVOLVER "No existe una ruta terrestre…"
  CAPTURAR otro error       → DEVOLVER "no disponible (motivo)"      // el MVP se muestra igual
  DEVOLVER formatear_tiempo(ruta.duración) + distancia de la ruta
FIN FUNCIÓN
```

### Fórmula de Haversine (`utils.calcular_distancia`)

```
φ1, φ2 ← latitudes en radianes;  Δφ ← φ2 − φ1;  Δλ ← diferencia de longitudes en radianes
a ← sen²(Δφ/2) + cos(φ1)·cos(φ2)·sen²(Δλ/2)
distancia_km ← 2 · R · arcsen( min(1, √a) )        con R = 6371 km
```

### Tiempo y formato (`utils.calcular_tiempo`, `utils.formatear_tiempo`)

```
calcular_tiempo(km, velocidad) = km / velocidad                // horas decimales; velocidad > 0
formatear_tiempo(horas):
  minutos_totales ← REDONDEAR(horas × 60)
  h, m ← DIVISIÓN ENTERA y RESTO de minutos_totales entre 60   // nunca sale "60 min"
  DEVOLVER h + " h " + m + " min"
```

## 4. Coordenadas (`api.obtener_coordenadas`) y caché (`cache.py`)

```
FUNCIÓN obtener_coordenadas(ciudad, pais)
  validar que ciudad y país no estén vacíos                    // ValueError
  llave ← normalizar(ciudad) + "|" + normalizar(pais)
  SI cache.get(llave) existe → DEVOLVER copia con desde_cache = Verdadero     // sin Internet
  resultados ← buscar_ubicacion(ciudad)                         // requests.get(..., timeout=10)
  SI no hay resultados → DEVOLVER None                          // la ciudad no existe
  coincidencias ← resultados cuyo país coincide con el escrito (nombre, código o alias)
  SI no hay coincidencias → repetir en inglés y filtrar de nuevo
  SI sigue sin haber       → DEVOLVER None                      // existe, pero no en ese país
  mejor ← coincidencia con mayor población
  ciudad ← Ciudad(nombre, país, latitud, longitud, ...)         // valida rangos; si no → ErrorServicio
  cache.set(llave, ciudad.to_dict())
  DEVOLVER datos con desde_cache = Falso
FIN FUNCIÓN

FUNCIÓN solicitar_json(...)          // única puerta de salida a Internet
  Timeout            → lanzar TiempoAgotado       (es un ConnectionError)
  ConnectionError    → lanzar ErrorConexion       (es un ConnectionError)
  HTTP 429           → lanzar ErrorServicio("demasiadas consultas")
  HTTP ≥ 400         → lanzar ErrorServicio(código)
  respuesta no JSON  → lanzar ErrorServicio
  DEVOLVER JSON

cache.py (en memoria):  get(clave) · set(clave, valor) · clear() · info() → {"entradas": n}
```

## 5. Opción 2 — Clima (extensión 1)

```
ciudad ← pedir_ciudad_existente("consulta")
datos  ← Open-Meteo Forecast (temperatura, humedad, viento, código de clima, pronóstico diario)
SI faltan los datos del clima actual → lanzar ErrorServicio
MOSTRAR temperatura, condiciones (código WMO → texto), humedad, viento, pronóstico (4 días)
```

## 6. Opción 3 — Divisas (extensión 2)

```
REPETIR submenú: 1 convertir | 2 ver monedas | 3 volver
  convertir:
    origen  ← pedir código de 3 letras (repite si es inválido)
    destino ← pedir código de 3 letras
    cantidad ← pedir número > 0 (rechaza letras, negativos, cero, valores enormes)
    tasas ← consultar ExchangeRate-API para la moneda de origen
    SI la moneda no está admitida → MonedaNoSoportada
    resultado ← cantidad × tasas[destino]
    MOSTRAR cantidad, resultado, tasa y fecha de actualización del proveedor
```

## 7. Opción 4 — Recursos comunitarios (propuesta LocalHelp)

```
ciudad    ← pedir_ciudad_existente("búsqueda")                // solo ciudad y país
categoría ← elegir 1..6 (repite si es inválida)
consulta  ← Overpass QL: elementos con las etiquetas de la categoría en un radio de 10 km
datos     ← api.solicitar_json(POST Overpass)
PARA cada elemento: SI no tiene nombre → omitir y contar; SI NO → guardar nombre y los datos que existan
ORDENAR por distancia al centro de la ciudad
SI no hay resultados → MOSTRAR "No se encontraron recursos…"
SI NO → MOSTRAR hasta 15 (datos faltantes = "no registrado") + atribución OpenStreetMap
```

## 8. Opciones 5, 6 y 7 — Solicitudes y estadísticas (sin Internet)

```
registrar:
  alias ← validar (2-30 caracteres; rechaza correos y teléfonos)
  ciudad, país ← validar_texto_lugar;  categoría ← 1..6
  descripción ← validar (5-300 caracteres; rechaza correos y teléfonos)
  MOSTRAR resumen; SI el usuario confirma:
      id ← "SOL-" + 8 caracteres hexadecimales únicos
      añadir {id, ..., estado:"pendiente", fechas} a data/solicitudes.json (escritura atómica)
      MOSTRAR confirmación con el id

consultar:  ver todas | ver pendientes | buscar por id | cambiar estado (pendiente, en proceso, completada, cancelada)

estadísticas:  leer el JSON y contar: total, por categoría, por estado, pendientes, completadas,
               porcentaje de completadas, ciudades distintas, primera y última solicitud
               MOSTRAR cache.info(); SI hay entradas, preguntar si se vacía el caché → cache.clear()

SI el JSON está dañado → copiarlo con otro nombre, avisar y empezar con una lista vacía
```
