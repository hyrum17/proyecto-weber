# Notas técnicas — estado de los pasos

**Integrantes:** Hyrum y Delside

## Qué se corrigió tras los comentarios de la maestra

La maestra indicó que la propuesta de LocalHelp estaba adelantada y que faltaba la base de los Pasos 6 y 7.
Ahora el **núcleo (opción 1) es la calculadora de distancias entre Ciudad y País** y todo lo demás se apoya en él.

| Pedido de la maestra | Dónde quedó |
|---|---|
| Renombrar `calcular_distancia_haversine` a `calcular_distancia(lat1, lon1, lat2, lon2)` | `utils.py` |
| Conversión a millas con `0.621371` | `utils.KM_A_MILLAS`, `utils.km_a_millas()` |
| Constantes `VELOCIDAD_AVION` y `VELOCIDAD_AUTO` | `utils.py` (800 y 80 km/h; configurables en `.env`) |
| Función que convierte horas decimales a `"X h Y min"` | `utils.formatear_tiempo()` (+ `utils.calcular_tiempo()`) |
| Consulta real a Open-Meteo con `requests.get(..., timeout=10)` | `api.obtener_coordenadas()` / `api.buscar_ubicacion()` |
| Devolver `None` si la ciudad no existe | `api.obtener_coordenadas()` |
| Lanzar `ConnectionError` si falla la red | `errores.ErrorConexion`, `TiempoAgotado` y `ErrorServicio` heredan de `ConnectionError` |
| Reemplazar la copia de `main.py` por la clase `Ciudad` (`__init__`, `distancia_a`, `__str__`) | `ciudad.py` |
| Usar `Ciudad` en `main.py` con el resumen y la aclaración de línea recta | `main.mostrar_resultado_distancia()` |
| Integrar `cache.py` (`get`, `set`, `clear`, `info`) con docstrings y README | `cache.py`, `api.obtener_coordenadas()`, opción 7, README sección 8 |
| Dos extensiones desde el menú sin perder el MVP | Opción 2 (clima) y opción 3 (monedas) |
| Módulo de recursos comunitarios como opción separada (aprobación previa, API real, solo Ciudad y País) | Opción 4; **falta la aprobación de la maestra** |

## Estado de los pasos

| Paso | Qué pide | Dónde quedó |
|---|---|---|
| 6 | MVP: distancia, millas, tiempos y resumen | `utils.py`, `main.py` (opción 1) |
| 7 | POO: clase `Ciudad` | `ciudad.py` |
| 5 | Consulta real de coordenadas | `api.py` |
| 8 | Extensiones y mejora de rendimiento | `clima.py`, `divisas.py`, `cache.py` |
| Propuesta propia | LocalHelp (requiere aprobación) | `recursos.py`, `solicitudes.py`, `estadisticas.py` |

## Decisiones técnicas

* **El MVP no depende de APIs de rutas.** Los tiempos de avión y auto se calculan con `distancia / velocidad`. La
  línea "Por carretera" (OSRM) es adicional: si falla, el resto del resultado se muestra igual.
* **Excepciones:** `api.py` convierte los errores de `requests` en excepciones propias que además son `ConnectionError`.
  `main.py` las captura y muestra un mensaje claro; nunca muestra trazas técnicas.
* **Caché:** solo coordenadas (no cambian). Clima, tasas, rutas y recursos no se guardan porque cambian.
* **Si la maestra no aprueba la propuesta LocalHelp:** basta quitar las líneas de las opciones 4 a 7 de `mostrar_menu()` y de
  `OPCIONES` en `main.py`. El núcleo y las extensiones no dependen de ellas.

## Casos de prueba del núcleo

| Caso | Resultado esperado |
|---|---|
| `Salt Lake City, Estados Unidos` → `Ciudad de Guatemala, Guatemala`, `km` | Resumen con coordenadas, ≈3,565 km / ≈2,215 millas, avión ≈4 h 27 min, auto ≈44 h 34 min, nota de línea recta |
| Origen vacío o solo espacios | Aviso y vuelve a preguntar |
| `Xyzabc, Nolandia` | "No se encontró la ciudad…" y vuelve a preguntar |
| `Madrid` con país `Guatemala` | "No se encontró la ciudad… en…" |
| Origen y destino iguales | Aviso y pide otro destino |
| Unidad `abc` | "Unidad no válida" y vuelve a preguntar |
| Letras en el menú | "Opción no válida" y vuelve al menú |
| Internet desactivado | "No hay conexión a Internet…" y vuelve al menú |
