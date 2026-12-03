# Arquitectura de LocalHelp

![Arquitectura](diagramas/arquitectura.png)

El programa se construyó en **capas que funcionan una encima de otra, sin reemplazarse**:

1. **Núcleo (MVP, Pasos 6 y 7):** `main.py` (opción 1) + `ciudad.py` + `utils.py` + `api.py`.
2. **Mejora de rendimiento (Paso 8):** `cache.py`, usado por `api.py`.
3. **Extensiones (Paso 8):** `clima.py` y `divisas.py` (opciones 2 y 3).
4. **Propuesta LocalHelp (requiere aprobación):** `recursos.py`, `solicitudes.py` y `estadisticas.py` (opciones 4 a 7).

## Capas

| Capa | Módulos | Responsabilidad |
|---|---|---|
| Interfaz | `main.py` | Menú, preguntas y presentación. Captura los errores y **siempre** regresa al menú. |
| Funciones | `clima.py`, `divisas.py`, `recursos.py`, `solicitudes.py`, `estadisticas.py` | Lógica de cada función, sin `input()` ni menús (se pueden probar solas). |
| Acceso externo | `api.py`, `cache.py` | Única salida a Internet (`solicitar_json`), coordenadas, rutas y caché en memoria. |
| Dominio | `ciudad.py`, `utils.py` | Clase `Ciudad`, Haversine (`calcular_distancia`), millas, velocidades, tiempos y validaciones. |
| Base | `config.py`, `errores.py` | Configuración/variables de entorno y excepciones propias. No importan nada del proyecto. |

## Dependencias (extraídas del código con `ast`)

```
main         → api, cache, ciudad, clima, config, divisas, errores, estadisticas, recursos, solicitudes, utils
api          → cache, ciudad, config, errores, utils
clima        → api, config, errores
divisas      → api, config, errores, utils
recursos     → api, config, errores, utils
estadisticas → config, solicitudes
solicitudes  → config, errores, utils
ciudad       → utils
utils        → config
cache, config, errores → (nada)
```

* **No hay importaciones circulares** (comprobado automáticamente con un recorrido DFS del grafo).
* **No hay módulos desconectados:** todos son importados desde `main.py` directa o indirectamente.
* Las dependencias van siempre «hacia abajo»: ninguna capa inferior importa a una superior.

## La clase `Ciudad` y su uso real

![Clase Ciudad](diagramas/clase_ciudad.png)

`api.obtener_coordenadas()` valida los datos de la API creando una `Ciudad` y devuelve un diccionario; `main.py`
crea el objeto con `Ciudad.from_dict(datos)` y lo usa para mostrar coordenadas y calcular la distancia
(`origen.distancia_a(destino)`, que llama a `utils.calcular_distancia`). `clima.py` y `recursos.py` reciben una
`Ciudad` como parámetro. La clase valida nombre, país y rangos de latitud (−90 a 90) y longitud (−180 a 180).

## Decisiones de diseño

1. **El MVP no depende de ninguna API de rutas.** Los tiempos de avión y auto son `distancia / velocidad` con las
   constantes de `utils.py`. La línea "Por carretera" (OSRM) se añade encima y, si falla, el resto se muestra igual.
2. **Una sola puerta a Internet (`api.solicitar_json`).** Traduce los fallos de `requests` a `ErrorConexion`,
   `TiempoAgotado` y `ErrorServicio`, que además son `ConnectionError`. Todos los módulos gestionan los errores igual.
3. **`None` para "no existe".** `api.obtener_coordenadas` devuelve `None` si la ciudad no existe (o no está en ese país);
   los fallos de red son excepciones. Así se distinguen "no hay resultado" y "no se pudo consultar".
4. **Caché en memoria, solo coordenadas.** Las coordenadas no cambian; clima, tasas, rutas y recursos sí, y no se guardan.
5. **Nada inventado.** Si un servicio falla, se informa. Los recursos sin nombre se omiten; los datos ausentes se muestran
   como «no registrado».
6. **Funciones locales independientes de la red.** `solicitudes.py` y `estadisticas.py` no importan `requests`.
7. **Escritura atómica del JSON** (archivo temporal + `os.replace`) y recuperación si el archivo se daña.
8. **Privacidad desde el diseño.** Solo ciudad y país; alias en vez de nombre real; se rechazan correos y teléfonos;
   `data/solicitudes.json` y `.env` están en `.gitignore`.

## Pruebas

`tests/` usa `pytest`. `conftest.py` bloquea la red real, vacía el caché entre pruebas y ofrece una `RedFalsa` con
respuestas con el formato de cada API. Cubren distancias, millas, formato de tiempos, validaciones, clase `Ciudad`,
caché, respuestas y errores de las APIs (`None` y `ConnectionError`), persistencia JSON (incluido un proceso separado),
menú y retorno al menú tras cada operación.
