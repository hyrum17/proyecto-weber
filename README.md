# LocalHelp — Sistema de asistencia comunitaria

**Integrantes:** Hyrum y Delside

Programa de consola en Python que **calcula la distancia entre dos ciudades** (núcleo del
proyecto) y, encima de ese núcleo, ofrece dos extensiones (clima y conversor de monedas) y
la propuesta propia **LocalHelp** (recursos comunitarios, solicitudes de asistencia y estadísticas).

![Arquitectura](docs/diagramas/arquitectura.png)

---

## 1. ¿Qué es LocalHelp?

LocalHelp es un asistente comunitario. Una persona (o un voluntario que la ayuda) puede
saber cuánto tardaría en llegar de una ciudad a otra, consultar el clima, convertir dinero,
encontrar dónde pedir ayuda cerca de una ciudad y dejar registrada una solicitud para dar seguimiento.

El programa está organizado en **tres capas que funcionan una encima de otra, sin reemplazarse**:

| Capa | Opción del menú | Estado |
|---|---|---|
| **Núcleo (MVP, Pasos 6 y 7):** calculadora de distancias entre Ciudad y País, con la clase `Ciudad` | 1 | Completo |
| **Extensiones (Paso 8):** clima y conversor de monedas | 2 y 3 | Completas |
| **Propuesta LocalHelp:** recursos comunitarios, solicitudes y estadísticas | 4, 5, 6 y 7 | Funciona; **requiere la aprobación previa de la maestra** |

Aprobación de la maestra para la propuesta LocalHelp (opciones 4 a 7): ☐ pendiente

> **Privacidad:** el programa solo pide **ciudad y país**. Nunca estados, códigos postales ni
> direcciones exactas. En las solicitudes se usa un alias (no el nombre real) y se rechazan
> correos y teléfonos.

## 2. ¿Qué problema resuelve?

Encontrar ayuda (comida, refugio, salud, educación) y planificar un desplazamiento normalmente
exige buscar en muchos sitios. LocalHelp reúne en un solo programa la información de viaje
(distancia en línea recta y tiempos estimados), el clima, las monedas, los recursos comunitarios
reales (OpenStreetMap) y un registro local de solicitudes que funciona **sin Internet**.

## 3. ¿Cómo funciona?

```
 main.py (menú) ──► Ciudad (ciudad.py) ──► utils.calcular_distancia (Haversine)
      │
      └──► api.py ──► cache.py (memoria) ──► Open-Meteo ... (servicios gratuitos de Internet)
```

1. El usuario escribe **ciudad y país** de origen y destino.
2. `api.obtener_coordenadas()` busca las coordenadas reales en **Open-Meteo** con
   `requests.get(..., timeout=10)`. Devuelve `None` si la ciudad no existe y lanza
   `ConnectionError` si falla la red.
3. `main.py` crea un objeto **`Ciudad`** por cada lugar y le pide `origen.distancia_a(destino)`.
4. Se muestra el resumen con la distancia **en línea recta** en km y millas y los tiempos estimados.

Todo se ejecuta desde `main.py` y después de cada operación **se vuelve al menú**. Si algo falla
(campo vacío, ciudad inexistente, sin Internet, servicio caído) se muestra un mensaje claro y el
programa **no se cierra**.

Servicios que utiliza (todos gratuitos y **sin clave de API**):

| Función | Servicio |
|---|---|
| Coordenadas de ciudades (núcleo) | [Open-Meteo Geocoding](https://open-meteo.com/en/docs/geocoding-api) |
| Clima y pronóstico | [Open-Meteo Forecast](https://open-meteo.com/en/docs) |
| Tasas de cambio | [ExchangeRate-API (endpoint abierto)](https://www.exchangerate-api.com/docs/free) |
| Tiempo por carretera (línea adicional) | [OSRM](https://project-osrm.org/) (servidor público de demostración) |
| Recursos comunitarios | [OpenStreetMap](https://www.openstreetmap.org/) vía [Overpass API](https://overpass-api.de/) |

## 4. Requisitos del sistema

* **Python 3.9 o superior** (desarrollado y probado con Python 3.12).
* La librería **requests** (se instala con `requirements.txt`).
* Windows, macOS o Linux.
* **Internet** para las opciones 1 a 4. Las opciones 5, 6 y 7 funcionan sin Internet.

## 5. Instalación

### 5.1 Instalar Python
1. Descarga Python 3 desde <https://www.python.org/downloads/>.
2. **Windows:** durante la instalación marca **"Add Python to PATH"**.
3. Comprueba la instalación en una terminal:

```bash
python --version
```

En macOS y Linux el comando puede ser `python3`.

### 5.2 Descargar el proyecto
Descomprime el ZIP (o usa `git clone`) y entra en la carpeta:

```bash
cd LocalHelp
```

### 5.3 (Recomendado) Crear un entorno virtual
```bash
python -m venv venv
# Windows (PowerShell):   venv\Scripts\Activate.ps1
# Windows (cmd):          venv\Scripts\activate.bat
# macOS / Linux:          source venv/bin/activate
```

### 5.4 Instalar las dependencias
```bash
python -m pip install -r requirements.txt
```

## 6. Cómo ejecutar el programa

```bash
python main.py
```

(En macOS/Linux: `python3 main.py`.) No hace falta ejecutar ningún otro archivo.

```
==========================================
          BIENVENIDO A LOCALHELP
    SISTEMA DE ASISTENCIA COMUNITARIA
==========================================

1. Calcular distancia entre ciudades
2. Consultar el clima
3. Conversor de monedas
4. Buscar recursos comunitarios
5. Registrar solicitud de asistencia
6. Consultar solicitudes
7. Estadísticas del sistema
8. Salir
```

> **Consejo:** en cualquier pregunta puedes escribir `cancelar` para volver al menú.

## 7. Cómo usar cada opción

### Opción 1 — Calcular distancia entre ciudades (núcleo / MVP)
Pregunta **ciudad y país de origen**, **ciudad y país de destino** y la **unidad** (`km` o `millas`).
Muestra las coordenadas reales de ambas ciudades, la distancia en **kilómetros y millas**
(destaca la unidad elegida) y los tiempos con formato `X h Y min`.

```
-----------------------------------------
RESULTADO DEL CÁLCULO
-----------------------------------------

ORIGEN:
Ciudad: Salt Lake City
País: Estados Unidos
Latitud: 40.7608
Longitud: -111.8911
...
DISTANCIA (en línea recta):
Kilómetros: 3,565.40 km   <-- unidad seleccionada
Millas: 2,215.44 mi

TIEMPO ESTIMADO:
Avión: 4 h 27 min   (a 800 km/h)
Automóvil: 44 h 34 min   (a 80 km/h)
Por carretera (servicio de rutas): ...
```

* **Distancia:** fórmula de **Haversine** (`utils.calcular_distancia`). Es **en línea recta**, no por carretera.
* **Millas:** kilómetros × `0.621371`.
* **Avión y automóvil:** `distancia ÷ velocidad` con las constantes `VELOCIDAD_AVION = 800 km/h` y
  `VELOCIDAD_AUTO = 80 km/h` de `utils.py`. Son estimaciones, **no horarios reales**: el avión no incluye
  escalas, aeropuertos ni esperas; el automóvil no incluye tráfico, paradas ni fronteras.
* **Por carretera (línea adicional):** si el servicio de rutas responde, muestra el tiempo de una ruta
  terrestre real. Si no existe ruta (por ejemplo, un océano de por medio) el programa lo advierte y avisa que el
  tiempo en automóvil es solo referencial. No reemplaza la estimación del núcleo.
* Validaciones: campos vacíos, solo espacios, ciudad inexistente, país que no corresponde, origen igual
  a destino, unidad incorrecta (`abc`) y fallos de red. En todos los casos vuelve a preguntar o regresa al menú.

### Opción 2 — Consultar el clima (Extensión 1)
Pide ciudad y país y muestra **temperatura, condiciones, humedad, viento** y un **pronóstico de 4 días**.

### Opción 3 — Conversor de monedas (Extensión 2)
Submenú: **1) Convertir** (moneda de origen, de destino y cantidad) o **2) Ver monedas admitidas**.
Admite `USD`, `GTQ`, `EUR` y cualquier otra moneda del proveedor. Muestra la **tasa** y la **fecha de
actualización**. Acepta `12.50` o `12,50` y rechaza letras, ceros y negativos.

### Opción 4 — Buscar recursos comunitarios (propuesta LocalHelp)
Pide **ciudad, país y categoría** (bancos de alimentos, refugios, centros de salud comunitarios, centros
educativos, servicios sociales, organizaciones de asistencia). Muestra los lugares registrados en
OpenStreetMap en un radio de 10 km, ordenados por cercanía y con los datos que existan (lo que falta aparece
como "no registrado"). Si no hay resultados, lo dice. **Confirma por teléfono o web antes de ir.**

### Opción 5 — Registrar solicitud de asistencia (propuesta LocalHelp)
Pide **alias**, **ciudad**, **país**, **categoría** y una **descripción breve**, muestra un resumen, pide confirmación
y genera un **identificador único** (por ejemplo `SOL-3B716B51`). Se guarda en `data/solicitudes.json` y
permanece después de cerrar el programa. No necesita Internet.

### Opción 6 — Consultar solicitudes (propuesta LocalHelp)
Ver todas, ver **pendientes**, buscar por identificador y **cambiar el estado** (`pendiente`, `en proceso`,
`completada`, `cancelada`). No necesita Internet.

### Opción 7 — Estadísticas del sistema (propuesta LocalHelp)
Total de solicitudes, por categoría, pendientes, completadas y resumen de actividad, calculados con las
solicitudes realmente guardadas. También muestra cuántas ciudades hay en el caché y permite vaciarlo.

### Opción 8 — Salir

## 8. Mejora de rendimiento: el caché (`cache.py`)

Cada vez que se busca una ciudad, `api.py` guarda sus coordenadas en un **caché en memoria**
(`cache.py`, con las funciones `get`, `set`, `clear` e `info`). Si se vuelve a buscar la misma ciudad
(aunque se escriba con otras mayúsculas o sin acentos) la respuesta es **instantánea**, **no gasta una
consulta a Internet** y aparece marcada como `(desde el caché)`.

* Solo se guardan ciudad, país y coordenadas (nada personal).
* Los datos viven mientras el programa está abierto: **se borran al cerrarlo**.
* El clima, las tasas de cambio, las rutas y los recursos **no** se guardan, porque cambian.
* En la opción 7 se ve cuántas ciudades hay guardadas y se puede vaciar el caché.

## 9. Las extensiones del Paso 8

* **Extensión 1 — Clima (`clima.py`, opción 2).** Convierte ciudad y país en coordenadas (con la misma `api.py` y
  su caché) y pide el clima a Open-Meteo. Gestiona ciudades inexistentes, entradas vacías, falta de conexión,
  tiempo de espera agotado y respuestas inesperadas.
* **Extensión 2 — Conversor de monedas (`divisas.py`, opción 3).** Consulta las tasas del día y calcula
  `cantidad × tasa`. Gestiona cantidades negativas, cero y letras, códigos inválidos o no admitidos y fallos de
  conexión. Las tasas no se guardan para no mostrar datos viejos.

Ambas se agregan al menú **sin modificar el núcleo** de la opción 1.

## 10. Cómo configurar las APIs

**No necesitas configurar nada**: ningún servicio usado requiere clave. Para cambiar las velocidades, el
tiempo de espera o las direcciones de los servicios:

1. Copia `.env.example` como `.env`:  `cp .env.example .env` (Windows: `copy .env.example .env`).
2. Edita los valores que quieras.
3. Vuelve a ejecutar `python main.py`.

Cualquier credencial futura se leerá **de variables de entorno o de `.env`**, que está en `.gitignore`
y **nunca debe subirse a GitHub**.

## 11. ¿Qué hacer si no hay Internet?

* Verás un mensaje como *"No hay conexión a Internet… Revisa tu conexión"* y volverás al menú; el programa **no se cierra**.
* **Siguen funcionando:** registrar solicitudes (5), consultarlas (6) y las estadísticas (7).
* Las **ciudades ya buscadas en esta sesión** salen del caché, así que se puede repetir el cálculo de distancia y tiempos
  sin Internet. Las ciudades nuevas, el clima, las monedas, las rutas y los recursos **necesitan Internet** y no se inventan.
* Revisa tu Wi-Fi o datos móviles y vuelve a intentarlo desde el menú.

## 12. Limitaciones

* La distancia es **en línea recta**, no por carretera.
* Los tiempos de avión y automóvil son estimaciones con velocidad constante; **no son horarios**. La estimación en
  automóvil no comprueba que exista una carretera: para eso está la línea "Por carretera".
* El tiempo por carretera lo calcula el servidor público de demostración de OSRM: puede ser lento, rechazar rutas muy
  largas o no estar disponible.
* El caché se borra al cerrar el programa.
* Los recursos comunitarios dependen de lo que los voluntarios hayan registrado en OpenStreetMap: puede haber lugares
  que no aparezcan o datos desactualizados. Los lugares sin nombre no se muestran.
* Si una ciudad tiene el mismo nombre en varios lugares de un país, se elige la más poblada.
* Las solicitudes se guardan **solo en tu equipo**; no se envían a ninguna organización.
* Los servicios gratuitos tienen límites de uso; si aparece "demasiadas consultas", espera unos minutos.
* Solo se ha verificado la ejecución con Python 3.12.

## 13. Pruebas automatizadas

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

Las pruebas **no usan Internet**: los servicios se simulan con *mocks* y cualquier intento de usar la red real
hace fallar la prueba.

## 14. Estructura del proyecto

```
LocalHelp/
├── main.py            Menú principal y flujos de usuario
├── api.py             Peticiones HTTP, coordenadas (Open-Meteo) y rutas terrestres
├── ciudad.py          Clase Ciudad (Paso 7)
├── utils.py           calcular_distancia, millas, VELOCIDAD_AVION/AUTO, formato "X h Y min", validaciones
├── cache.py           Caché en memoria: get, set, clear, info
├── clima.py           Extensión 1
├── divisas.py         Extensión 2
├── recursos.py        Propuesta LocalHelp: recursos comunitarios
├── solicitudes.py     Propuesta LocalHelp: solicitudes en JSON
├── estadisticas.py    Propuesta LocalHelp: estadísticas
├── config.py          Configuración y variables de entorno
├── errores.py         Excepciones propias
├── data/              solicitudes.json (se genera al usar el programa)
├── docs/              README, pseudocódigo, arquitectura, notas técnicas y diagramas
├── tests/             Pruebas automatizadas (pytest)
└── requirements.txt · requirements-dev.txt · .gitignore · .env.example
```

Más detalle en [`docs/notas_tecnicas.md`](docs/notas_tecnicas.md) (estado de cada paso),
[`docs/arquitectura.md`](docs/arquitectura.md) y [`docs/pseudocodigo.md`](docs/pseudocodigo.md).

## 15. Privacidad

Solo se piden ciudad y país (nunca direcciones exactas, estados ni códigos postales); se usan alias en lugar de nombres
reales y se rechazan correos y teléfonos. No hay claves ni datos personales en el código. `data/solicitudes.json` y
`.env` están en `.gitignore` para no publicar datos reales.
