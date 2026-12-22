# Mi Agente IA

Agente de inteligencia artificial desarrollado en Python que utiliza un modelo LLM para mantener conversaciones, ejecutar herramientas externas (*Tools*) y conservar conocimientos útiles entre sesiones mediante memoria persistente y recuperación semántica.

El proyecto utiliza LLM como proveedor del modelo de lenguaje, la API compatible con Chat Completions. Los embeddings se calculan en local con `sentence-transformers`.

> Para una instalación paso a paso en Windows, consulta `quickStart.md`. Para el detalle de la memoria, consulta `resumen_agente.md`.

## 1. Tecnologías utilizadas

| Tecnología            | Función                                             |
| --------------------- | --------------------------------------------------- |
| Python 3.13.3         | Lenguaje de programación                            |
| Cursor                | Entorno de desarrollo (IDE)                         |
| Git (rama `dev`)      | Control de versiones; los cambios se confirman en `dev` |
| Groq                  | Proveedor de inferencia del modelo                  |
| GPT-OSS 120B          | Modelo de lenguaje          |
| OpenAI Python SDK     | Comunicación con el modelo                          |
| python-dotenv         | Gestión de variables de entorno                     |
| ddgs                  | Búsquedas en Internet                               |
| tzdata                | Base de datos de zonas horarias (Windows)           |
| sentence-transformers | Embeddings locales para la memoria semántica        |

Modelo de embeddings: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (vectores de 384 dimensiones).

## 2. Requisitos previos

Antes de comenzar, necesitamos:

- Python 3.13 o superior.
- Cursor instalado.
- Una cuenta en Groq.
- Una clave API del Proveedor que se use.
- Una cabecera si el proveedor asi lo requiere.
- Conexión a Internet (la primera ejecución descarga los pesos del modelo de embeddings).

### Obtener la API Key por ejemplo:

Registrarse en:

[https://console.groq.com/](https://console.groq.com/)

Crear una clave API desde:

[https://console.groq.com/keys](https://console.groq.com/keys)

La API Key permite que nuestro programa se autentique con Groq.

**Importante:** la clave API es privada. Nunca debe publicarse en GitHub ni compartirse. Si se filtra, hay que revocarla en Groq y crear otra.

## 3. Estructura del proyecto

```text
mi_agente/
│
├── .venv/                  # Entorno virtual Python
│
├── data/                   # Datos locales (ignorados por Git; se crean al ejecutar)
│   └── .gitkeep            # Mantiene la carpeta en el repositorio
│
├── docs/
│   └── notas-embeddings-antiguas.md  # Apuntes de aprendizaje (no describen la implementación actual)
│
├── evaluacion/             # Banco de pruebas de extremo a extremo contra main.py
│   ├── banco_preguntas.json     # 26 casos con lo que se espera de cada uno
│   ├── datos_semilla/knowledge.json  # Conocimientos de ejemplo con embeddings
│   ├── ejecutar_banco.py        # Lanza main.py y evalua las respuestas
│   └── LEEME.md                 # Como usar el banco
│
├── skills/                 # Habilidades en formato SKILL.md
│   ├── explicaciones-paso-a-paso/SKILL.md
│   └── revision-codigo/SKILL.md
│
├── tests/                  # Pruebas automáticas y scripts manuales
│
├── main.py                 # Punto de entrada del programa
├── agent.py                # Lógica principal del agente
├── memory.py               # Memoria: guardado, carga y recuperación
├── tools.py                # Definición y ejecución de herramientas
├── skills.py               # Carga y catálogo de habilidades (SKILL.md)
├── migrate_knowledge.py    # Migración puntual de las claves antiguas de knowledge.json
│
├── .env                    # Variables de entorno y API Key (no se sube a Git)
├── .env.example            # Plantilla de .env sin credenciales
├── .gitignore              # Archivos excluidos de Git
├── requirements.txt        # Dependencias del proyecto
├── requirements-dev.txt    # Dependencias de desarrollo (pytest, ruff)
├── pyproject.toml          # Configuración de ruff, pytest y mypy
├── README.md               # Documentación general
├── quickStart.md           # Guía rápida de instalación
└── resumen_agente.md       # Resumen técnico del agente y la memoria
```

### Responsabilidad de cada archivo

**main.py**

Punto de entrada de la aplicación. Gestiona la interacción con el usuario y utiliza la clase `Agent`.

**agent.py**

Contiene la clase `Agent`, que gestiona:

- La conexión con el modelo.
- El historial de conversación.
- El envío de mensajes al LLM.
- La recepción de solicitudes de herramientas.
- La ejecución de herramientas.
- El ciclo de razonamiento y respuesta (`_loop()`).
- El control de errores y el límite de iteraciones.
- La recuperación de conocimientos antes de responder (`ask()`).

**memory.py**

Contiene la clase `Memory`, que gestiona:

- El guardado y la carga del historial (`conversation.json`).
- El guardado y la carga de conocimientos (`knowledge.json`), con control de duplicados.
- La generación de embeddings.
- La búsqueda por categorías, por similitud y la híbrida.

**tools.py**

Contiene las herramientas disponibles para el agente:

- Consulta de fecha y hora.
- Calculadora.
- Búsqueda en Internet.
- Carga de habilidades (`load_skill`).

También contiene el catálogo `OPENAI_TOOLS` y la función `execute_tool()`.

**skills.py**

Carga las habilidades en formato `SKILL.md`: lee el frontmatter (`name` y `description`), construye el catálogo que se añade al prompt de sistema y devuelve el contenido completo cuando el modelo llama a `load_skill`.

**.env**

Almacena las credenciales y la configuración del proveedor.

**requirements.txt**

Contiene las dependencias necesarias para instalar el proyecto.

## 4. Crear el entorno virtual

Abrir la carpeta del proyecto desde Cursor.

Abrir el terminal integrado y ejecutar:

### Crear entorno virtual

```powershell
py -m venv .venv
```

### Activar entorno virtual

En Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación, habilita la política solo para la sesión actual:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Al activarse correctamente aparecerá:

```text
(.venv) PS C:\Users\...\mi_agente>
```

El entorno virtual permite mantener las dependencias del proyecto aisladas de la instalación global de Python.

### Actualizar pip

```powershell
python -m pip install --upgrade pip
```

## 5. Instalar dependencias

Con el entorno virtual activo:

```powershell
pip install -r requirements.txt
```

### Descripción de las librerías

| Librería              | Descripción                                                            |
| --------------------- | ---------------------------------------------------------------------- |
| openai                | SDK para comunicarse con la API compatible de Groq                     |
| python-dotenv         | Carga variables de entorno desde `.env`                                |
| ddgs                  | Permite realizar búsquedas web mediante DuckDuckGo                     |
| tzdata                | Datos de zonas horarias necesarios para `ZoneInfo` en Windows          |
| sentence-transformers | Calcula embeddings en local; instala también PyTorch, por lo que la instalación es grande y puede tardar |

### Actualizar requirements.txt

`requirements.txt` fija las versiones de las librerías directas. Cuando instales o actualices algo y compruebes que el agente funciona:

```powershell
pip freeze | findstr /i "openai python-dotenv ddgs tzdata sentence-transformers"
```

Copia esas versiones a `requirements.txt`. Evita volcar `pip freeze` completo en el archivo: incluiría decenas de dependencias indirectas.

## 6. Configuración de variables de entorno

Crear un archivo llamado `.env` en la raíz del proyecto.

Contenido:

```env
LLM_API_KEY=tu_clave_api
LLM_MODEL=
LLM_BASE_URL=
```

Descripción:

| Variable      | Función                                        |
| ------------- | ---------------------------------------------- |
| LLM_API_KEY  | Clave de autenticación del proveedor           |
| LLM_MODEL    | Modelo de lenguaje seleccionado                |
| LLM_BASE_URL | URL base del proveedor (compatible con OpenAI) |

El archivo `.env` es leído mediante `python-dotenv`:

```python
from dotenv import load_dotenv

load_dotenv()
```

Para obtener las variables:

```python
import os

api_key = os.getenv("LLM_API_KEY")
model = os.getenv("LLM_MODEL")
base_url = os.getenv("LLM_BASE_URL")
```

### Protección de credenciales y datos

`.gitignore` excluye `.env`, `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `.ruff_cache/` y `.mypy_cache/`. También excluye los datos locales, porque pueden contener información personal:

```gitignore
data/*.json
data/*.bak
```

`data/conversation.json` y `data/knowledge.json` se crean al ejecutar el agente y no se versionan. La carpeta se mantiene en Git gracias a `data/.gitkeep`.

Antes de cada commit, comprueba con `git status` que ni `.env` ni `data/*.json` aparecen en la lista.

## 7. Configuración del cliente del LLM

Utilizamos el SDK de OpenAI para comunicarnos con el proveedor configurado (por ejemplo, Groq).

```python
from openai import OpenAI

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL")
)
```

Aunque utilizamos la biblioteca `openai`, las peticiones se dirigen al servidor indicado por `LLM_BASE_URL`.

También sirve para otros proveedores compatibles con OpenAI cambiando `LLM_BASE_URL`, `LLM_MODEL` y la clave. Por ejemplo, OpenCode Zen Go (`https://opencode.ai/zen/go/v1`, modelo `deepseek-v4.1-flash`): ese gateway exige la cabecera `x-opencode-session` en cada petición; el agente la añade automáticamente cuando la URL apunta a un dominio `opencode.ai`, con un identificador estable por conversación (`OPENCODE_SESSION_ID` permite fijarlo).

El modelo seleccionado es:

```text
openai/gpt-oss-120b
```

La API utilizada es Chat Completions.

```python
respuesta = client.chat.completions.create(
    model=model,
    messages=mensajes
)
```

## 8. Herramientas disponibles (Tools)

El agente dispone de cuatro herramientas.

### 8.1. Fecha y hora

Herramienta: `get_datetime`

Devuelve la fecha y la hora, con soporte de zonas horarias mediante `ZoneInfo` (parámetro opcional `timezone`, por ejemplo `Europe/Madrid`). En Windows requiere el paquete `tzdata`.

### 8.2. Calculadora

Herramienta: `calculate`

Evalúa expresiones matemáticas mediante un árbol AST y una lista permitida de operaciones. **No utiliza `eval`**, por lo que no ejecuta código arbitrario.

Ejemplo de consulta al agente:

```text
¿Cuánto es 25 * 4?
```

### 8.3. Búsqueda web

Herramienta: `search_web`

Utiliza `ddgs` para buscar información en Internet.

Devuelve hasta cinco resultados con:

- Título.
- Enlace (URL).
- Fragmento de texto.

No abre ni lee las páginas enlazadas: el agente responde con los fragmentos obtenidos.

### 8.4. Carga de habilidades (skills)

Herramienta: `load_skill`

Cada habilidad vive en `skills/<nombre>/SKILL.md` y empieza con un frontmatter sencillo:

```markdown
---
name: mi-habilidad
description: Cuándo debe usar el modelo esta habilidad.
---

Instrucciones en Markdown...
```

Al arrancar, el agente añade al prompt de sistema un catálogo con el nombre y la descripción de cada habilidad. Cuando la petición encaja con una descripción, el modelo llama a `load_skill`, recibe el cuerpo completo del `SKILL.md` y sigue sus instrucciones antes de responder. El detalle no se carga hasta ese momento.

El proyecto incluye dos ejemplos: `explicaciones-paso-a-paso` y `revision-codigo`. Para añadir una habilidad basta crear su carpeta y su `SKILL.md`; para quitarla, borrar la carpeta.

## 9. Arquitectura de Tools

Las herramientas se dividen en dos partes:

**A. Implementación Python**

Son funciones reales que ejecutan las operaciones.

**B. Catálogo OPENAI_TOOLS**

Describe las herramientas al modelo para que pueda decidir cuándo utilizarlas y qué argumentos necesita. El modelo las selecciona con `tools=OPENAI_TOOLS` y `tool_choice="auto"`.

Estructura de una entrada del catálogo (versión simplificada; el catálogo completo está en `tools.py`):

```python
{
    "type": "function",
    "function": {
        "name": "calculate",
        "description": "Evalúa una expresión matemática.",
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {"type": "string"}
            },
            "required": ["expression"]
        }
    }
}
```

El catálogo informa al modelo, pero no ejecuta las funciones. La ejecución real corresponde a Python.

## 10. Funcionamiento del agente

### 10.1. Tool Calling

1. El usuario envía una pregunta.
2. El agente recupera, si hace falta, los conocimientos relevantes de la memoria (sección 11).
3. El agente incorpora la pregunta al historial.
4. Python envía la conversación y el catálogo de herramientas al LLM.
5. El LLM decide si necesita utilizar alguna herramienta.
6. Si la necesita, devuelve una solicitud `tool_calls`.
7. Python interpreta los argumentos JSON y ejecuta la función correspondiente.
8. El resultado se incorpora al historial mediante `role=tool`.
9. El agente vuelve a consultar al LLM.
10. El modelo genera la respuesta definitiva.

```text
 USUARIO -> main.py -> agent.py ->  LLM
                                     |
                         ¿Necesita una Tool?
                          /                \
                        NO                 SÍ
                         |                  |
                         |            tool_calls
                         |                  |
                         |        execute_tool()
                         |                  |
                         |         role=tool -> volver al LLM
                         |                  |
                         +------------------+
                                     |
                              RESPUESTA FINAL
```

### 10.2. Control del bucle

En `agent.py` se define:

```python
MAX_ITERATIONS = 5
```

Es un tope para que una cadena de herramientas no se quede dando vueltas. Además:

- Si el modelo repite una herramienta con los mismos argumentos, se reutiliza el resultado anterior.
- La última iteración se hace sin herramientas, para que el modelo redacte la respuesta con lo ya obtenido.
- Antes de añadir los mensajes `role: tool`, se incorpora al contexto el mensaje del asistente con las solicitudes de herramientas, para mantener la secuencia que exige Groq.

## 11. Memoria

El agente separa el historial de la sesión de los conocimientos que aprende.

| Elemento              | Archivo                  | Función                                          |
| --------------------- | ------------------------ | ------------------------------------------------ |
| Memoria temporal      | `self.messages`          | Mensajes durante la ejecución                    |
| Historial persistente | `data/conversation.json` | Guarda el historial de la sesión                 |
| Conocimientos         | `data/knowledge.json`    | Datos útiles con categoría y embedding           |

### 11.1. Almacenamiento de conocimientos

`identify_knowledge()` usa el modelo para extraer información relevante y asignarle una categoría. Solo acepta las categorías permitidas; cualquier otra se descarta. `Memory.save_knowledge_item()` evita duplicados y genera el embedding.

Categorías permitidas (valores de datos, se mantienen en español): `proyecto`, `tecnologia`, `proveedor`, `herramienta`, `preferencia` y `objetivo`.

### 11.2. Recuperación por intención

`identify_intent()` pide al LLM un JSON con las categorías de memoria que necesita la pregunta. Valida estructura, tipos y nombres, y devuelve un diccionario con `status` (`ok`, `none`, `invalid_response` o `invalid_json`) y `categories`. Si la pregunta no necesita memoria, no se recupera nada. Si la API falla, `ask()` registra un aviso y continúa con `status`: `unavailable` y sin memoria.

### 11.3. Recuperación semántica y híbrida

- `search_semantic_knowledge()` compara vectores mediante similitud coseno.
- `search_hybrid_knowledge()` combina categoría y similitud: solo devuelve conocimientos de la categoría pedida, con umbral normal `0.20` y un respaldo de `0.05` si ninguno lo alcanza.
- `search_knowledge_by_categories()` coordina varias categorías, limita los resultados por categoría y elimina duplicados.

Los umbrales `0.20` y `0.05` son valores experimentales del proyecto, no valores universales. No se ajustan hasta revisarlos con más consultas reales.

### 11.4. Contexto temporal

`ask()` inserta los conocimientos recuperados como un mensaje de sistema en una copia temporal de los mensajes y restaura el historial original en un bloque `finally`. Así, la memoria recuperada no pasa a formar parte permanente del historial.

## 12. Ejecutar el proyecto

Activar el entorno virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

Ejecutar:

```powershell
python main.py
```

El programa mostrará:

```text
Agente listo. Escribe 'salir' para terminar.
```

Ejemplos de peticiones:

```text
¿Qué hora es en Europe/Madrid?
```

```text
¿Cuánto es 125 * 48?
```

```text
Busca información sobre Symfony 7.
```

```text
¿Cuál es mi proyecto?
```

```text
¿Qué lenguaje utilizo?
```

Para terminar:

```text
salir
```

La primera ejecución puede tardar más porque descarga los pesos del modelo de embeddings.

Las trazas internas usan el módulo `logging`. El nivel por defecto es `INFO`; `LOG_LEVEL=DEBUG` añade el detalle de las herramientas y de la memoria, y `LOG_LEVEL=WARNING` deja solo los avisos.

### Pruebas

Instalar las dependencias de desarrollo y ejecutar `pytest` desde la raíz:

```powershell
pip install -r requirements-dev.txt
pytest
```

`pytest` ejecuta las pruebas automáticas: `tests/test_memory.py` (memoria en un directorio temporal, sin tocar `data/`), `tests/test_agent.py` (`ask()` con cliente y memoria falsos, sin llamar a Groq) y `tests/test_banco_evaluacion.py` (utilidades del banco de evaluación, sin API) y `tests/test_skills.py` (carga de SKILL.md y herramienta `load_skill`). Los scripts `tests/check_*.py`, `tests/test_loop.py`, `tests/test_identify.py` y `tests/test_retrieve_knowledge.py` son comprobaciones manuales que se lanzan con `python tests/<archivo>.py`; los dos últimos llaman a Groq y necesitan `.env`.

**Banco de extremo a extremo.** Para probar el agente ejecutando `main.py` como lo haría una persona:

```powershell
python evaluacion/ejecutar_banco.py
python evaluacion/ejecutar_banco.py --grupo memoria
python evaluacion/ejecutar_banco.py --ids M01,G02,T01
```

Arranca `main.py` en un directorio temporal con una semilla de seis conocimientos (sin tocar tu `data/`), le envía 26 preguntas una a una y comprueba las categorías detectadas, las herramientas ejecutadas, las palabras clave de las respuestas y que los conocimientos de aprendizaje queden guardados con la categoría correcta en `knowledge.json`; en S01 se comprueba además que el agente cargue una habilidad con `load_skill`. Una pasada completa consume unas 82 peticiones a Groq (el plan gratuito permite 100 al día): el banco acepta `--pausa`, filtros por grupo o ID y `--solo-fallos` para repetir únicamente los casos que fallaron en el último informe. Detalles en `evaluacion/LEEME.md`.

## 13. Conceptos de inteligencia artificial aprendidos

| Concepto              | Significado                                                        |
| --------------------- | ------------------------------------------------------------------ |
| LLM                   | Modelo de lenguaje que interpreta y genera respuestas              |
| Agent                 | Programa que coordina el modelo y las herramientas                 |
| Tool                  | Función externa que el agente puede utilizar                       |
| Tool Calling          | Mecanismo por el que el modelo solicita ejecutar una herramienta   |
| Tool Execution        | Ejecución real de la función por Python                            |
| Tool Response         | Resultado devuelto al modelo                                       |
| System Prompt         | Instrucciones que definen el comportamiento del agente             |
| Context / History     | Historial de mensajes de la conversación                           |
| JSON Arguments        | Parámetros que el modelo proporciona para ejecutar una herramienta |
| Embedding             | Vector numérico que representa el significado de un texto          |
| Similitud coseno      | Medida de parecido entre dos vectores                              |
| Recuperación híbrida  | Combinar categoría (intención) y similitud semántica               |

## 14. Estado actual del proyecto

### Funcionalidades implementadas

- [x] Entorno virtual Python.
- [x] Conexión con Groq y configuración mediante `.env`.
- [x] Comunicación con GPT-OSS 120B.
- [x] Conversación con el usuario e historial de mensajes.
- [x] Herramientas: calculadora, fecha y hora, búsqueda web.
- [x] Tool Calling, ejecución desde Python y devolución de resultados al LLM.
- [x] Control de errores de API y límite de iteraciones.
- [x] Memoria persistente de conversación (`conversation.json`).
- [x] Memoria de conocimientos (`knowledge.json`).
- [x] Recuperación por intención.
- [x] Recuperación semántica con embeddings locales.
- [x] Recuperación híbrida (categoría + similitud), probada.
- [x] Pruebas automáticas con pytest (`test_memory.py`, `test_agent.py`).
- [x] Registro de actividad con `logging` (`LOG_LEVEL`) y degradación ante fallos de memoria.

### Próximas mejoras previstas

- [ ] Revisar los umbrales de similitud (`0.20` y `0.05`) con los resultados del banco de evaluación.
- [ ] Incorporar nuevas herramientas.
- [ ] Añadir validación de argumentos.
- [ ] Separar configuración y lógica del agente.
- [ ] Ampliar las pruebas a `tools.py` y a los scripts manuales.
- [ ] Implementar una arquitectura más avanzada de agentes.

## 15. Consideraciones de seguridad

- No publicar nunca el archivo `.env`.
- No mostrar la clave API en los registros.
- `data/*.json` están fuera de Git porque pueden contener información personal; no volver a añadirlos con `git add -f`.
- Revisar los argumentos y resultados de las herramientas antes de usar `LOG_LEVEL=DEBUG` en un entorno compartido.
- Validar los argumentos recibidos del modelo.
- Limitar las operaciones que pueden ejecutar las herramientas.
- Tratar los resultados de `search_web` como datos, no como instrucciones.
- Controlar los errores devueltos por servicios externos.
- No ejecutar código arbitrario generado por el LLM.

## 16. Control de versiones

- El trabajo diario se confirma en la rama `dev`.
- Cuando una versión funciona y está probada, se fusiona a `main`.
- Commits pequeños, con mensajes que describan el cambio.

## 17. Convenciones de nombres

- **Inglés** para los identificadores: clases, funciones, variables, atributos, claves JSON y nombres de archivo `.py` (`search_web`, `load_knowledge`, `category`).
- **Español** para comentarios, docstrings, mensajes al usuario, instrucciones al modelo y los valores de categoría (`proyecto`, `tecnologia`, `proveedor`, `herramienta`, `preferencia`, `objetivo`).
- Los nombres de las herramientas y sus parámetros (`get_datetime`, `calculate`, `search_web`, `load_skill`; `timezone`, `expression`, `query`, `max_results`, `name`) forman parte del catálogo que ve el modelo: si se cambian, hay que cambiarlos también en `OPENAI_TOOLS` y en las instrucciones.
- Formato con Ruff (`ruff format .`) antes de cada commit.

---

## Referencias

- Cursor: [https://cursor.com/](https://cursor.com/)
- Python: [https://www.python.org/](https://www.python.org/)
- Groq Console: [https://console.groq.com/](https://console.groq.com/)
- Groq API Documentation: [https://console.groq.com/docs](https://console.groq.com/docs)
- OpenAI Python SDK: [https://github.com/openai/openai-python](https://github.com/openai/openai-python)
- python-dotenv: [https://pypi.org/project/python-dotenv/](https://pypi.org/project/python-dotenv/)
- ddgs: [https://pypi.org/project/ddgs/](https://pypi.org/project/ddgs/)
- Sentence Transformers: [https://www.sbert.net/](https://www.sbert.net/)

---

**Proyecto:** mi_agente

**Lenguaje:** Python 3.13.3

**Proveedor LLM:** Groq

**Modelo:** GPT-OSS 120B

**Embeddings:** paraphrase-multilingual-MiniLM-L12-v2 (local)

**API:** Chat Completions

**Estado:** Agente con Tool Calling y memoria semántica híbrida.
