# Banco de pruebas de extremo a extremo

Este directorio sirve para probar el agente tal y como lo usa una persona:
ejecutando `python main.py` y escribiendo preguntas en la consola. El banco
automático hace exactamente eso: arranca `main.py` como subproceso, le envía
las preguntas una a una por la entrada estándar y revisa las respuestas.

## Contenido

- `banco_preguntas.json`: 26 casos con la pregunta, las categorías de memoria
  esperadas, las herramientas que debería ejecutar, palabras que deben (o no)
  aparecer en la respuesta y, en aprendizaje, el conocimiento que debe quedar
  guardado. Grupos: `memoria` (11), `general` (6), `herramienta` (2),
  `habilidad` (1: S01 con `load_skill`) y `aprendizaje` (6: tres pares Rust,
  OpenRouter y Rich).
- `datos_semilla/knowledge.json`: seis conocimientos de ejemplo (uno por
  categoría) con sus embeddings ya calculados. El banco no toca tus datos
  reales de `data/`: los copia a un directorio temporal en cada ejecución.
- `ejecutar_banco.py`: el lanzador. Arranca `main.py` una sola vez, pregunta
  una a una y muestra el progreso.
- `resultados/`: se crea al ejecutar el banco y guarda un `.json` y un `.md`
  por ejecución. Está ignorado por Git.

## Uso

Desde la raíz del proyecto, con el entorno virtual activo:

```powershell
python evaluacion/ejecutar_banco.py
```

El script usa automáticamente el Python de `.venv` aunque lo llames desde
fuera. Necesita `LLM_API_KEY` en `.env` o en el entorno. La primera pregunta
tarda ~30 s porque `main.py` carga el modelo de embeddings; después cada
pregunta suele tardar unos segundos.

Opciones útiles:

```powershell
# Solo un grupo: memoria, general, herramienta o aprendizaje
python evaluacion/ejecutar_banco.py --grupo memoria

# Unos pocos casos para una prueba rápida (los pares de aprendizaje se añaden solos)
python evaluacion/ejecutar_banco.py --ids M01,G02,T01
python evaluacion/ejecutar_banco.py --grupo memoria --limite 3

# Repetir solo los fallos del último informe (o de uno concreto)
python evaluacion/ejecutar_banco.py --solo-fallos
python evaluacion/ejecutar_banco.py --solo-fallos evaluacion/resultados/resultado_20261222_124731.json

# Esperar entre preguntas (útil si la API limita el ritmo de peticiones)
python evaluacion/ejecutar_banco.py --pausa 2

# Cambiar el tiempo máximo de la sesión (por defecto 1200 s) o no guardar resultado
python evaluacion/ejecutar_banco.py --timeout 1800
python evaluacion/ejecutar_banco.py --grupo general --sin-guardar
```

Mientras se ejecuta verás una línea por pregunta:

```text
  [1/21] M01 respondido (29 s)
  [2/21] M02 respondido (31 s)
```

Código de salida: `0` si todos los casos pasan, `1` si alguno falla y `2` si
faltan requisitos (por ejemplo, la clave de Groq). Si una pregunta se queda
colgada y se agota `--timeout`, el lanzador mata el proceso e indica el caso
en curso y las últimas líneas del agente.

## Corregir y volver a probar solo los fallos

Cuando un informe trae fallos, lo rápido es corregir y relanzar solo esos IDs:
`--solo-fallos` lee el informe JSON, selecciona los casos con estado `FALLA` y
los pasa otra vez por `main.py`. Gasta solo las peticiones de esos casos.
Si el fallo es A02, A04 o A06, se añade automáticamente su caso previo
(A01, A03 o A05; campo `requiere` del banco), porque sin la afirmación previa
no habría conocimiento que recuperar.
Después conviene lanzar la pasada completa para comprobar que no hay
regresiones en el resto.

Sin ruta, `--solo-fallos` usa el informe `resultado_*.json` más reciente de
`evaluacion/resultados/`; si acabas de lanzar solo los fallos y ya pasan, ese
nuevo informe no tendrá fallos, así que indica la ruta del informe anterior si
quieres repetirlos. Se puede combinar con `--grupo` o `--ids`.

## Cuota de Groq

Cada pregunta gasta unas **3 peticiones** al modelo: una para identificar
conocimientos, otra para identificar la intención y otra para responder; las
preguntas con herramientas suelen gastar una más. Una pasada completa de los
26 casos ronda las **82 peticiones**.

El plan gratuito de Groq permite **100 peticiones al día** por organización.
Si se agota la cuota (error 429), las respuestas del agente serán mensajes de
error y el banco las marcará como fallos. Para no quedarte sin cuota:

- ejecuta grupos sueltos (`--grupo memoria`, `--grupo general`, ...) cuando
  estés iterando;
- usa `--ids` para una prueba de humo antes de lanzar todo;
- añade `--pausa 2` si quieres espaciar las peticiones.

## Qué comprueba cada caso

| Campo del banco       | Comprobación                                                                 |
| --------------------- | ---------------------------------------------------------------------------- |
| `categorias`          | Categorías devueltas por `identify_intent()` (se leen de la traza `DEBUG`)   |
| `herramientas`        | Herramientas ejecutadas realmente (`calculate`, `get_datetime`, `search_web`, `load_skill`) |
| `debe_contener`       | Todas esas palabras aparecen en la respuesta (sin distinguir acentos/mayúsculas) |
| `debe_contener_alguno`| Al menos una de esas palabras aparece en la respuesta                        |
| `no_debe_contener`    | Ninguna de esas palabras aparece (por ejemplo, para detectar fugas de memoria) |
| `aprende`             | En aprendizaje, el `knowledge.json` temporal contiene la categoría y palabra indicadas |
| `respuesta_no_vacia`  | Siempre se comprueba que el agente responde algo                             |

El caso S01 comprueba que el agente cargue una habilidad del directorio
`skills/` del proyecto mediante `load_skill`.

Para leer la intención y las herramientas, el lanzador fuerza `LOG_LEVEL=DEBUG`
en el subproceso. El resto de la salida de `main.py` no se modifica.

## Cómo se ejecuta por dentro

```text
ejecutar_banco.py
  ├─ copia datos_semilla/knowledge.json a <temp>/data/knowledge.json
  ├─ arranca: .venv\Scripts\python.exe main.py   (cwd = <temp>)
  ├─ por cada caso escribe la pregunta por stdin y espera su respuesta
  ├─ lee stdout: bloques "Tú: Agente: ..."
  ├─ lee stderr (LOG_LEVEL=DEBUG): "Intención de memoria: {...}" y herramientas
  ├─ lee <temp>/data/knowledge.json para comprobar los campos "aprende"
  └─ evalúa, imprime resumen y guarda evaluacion/resultados/resultado_<fecha>.{json,md}
```

Todas las preguntas van en la misma sesión, así que el historial de
conversación crece igual que en un uso real. En `aprendizaje` hay tres pares
(afirmación + pregunta): A01/A02 (Rust), A03/A04 (OpenRouter) y A05/A06 (Rich).
Las preguntas A02, A04 y A06 declaran `requiere` su afirmación previa, y los
filtros `--ids`, `--grupo` y `--solo-fallos` añaden las dependencias
automáticamente. Además, `aprende` comprueba en el `knowledge.json` temporal que
el dato quedó guardado con la categoría esperada.

## Uso manual (sin lanzador)

También puedes lanzar `python main.py` y escribir a mano las preguntas de
`banco_preguntas.json`. Para probar la recuperación de memoria con datos
controlados sin tocar tus datos reales:

1. Copia `evaluacion/datos_semilla/knowledge.json` en `data/knowledge.json`
   (haz antes una copia de tu `data/` si te importa su contenido).
2. Ejecuta `python main.py` y pega las preguntas del banco una a una.
3. Compara las respuestas con `categorias`, `debe_contener` y
   `no_debe_contener`.
