# Mi Agente IA

Agente de inteligencia artificial desarrollado en Python que utiliza un modelo LLM para mantener conversaciones y ejecutar herramientas externas (*Tools*) según las necesidades del usuario.

El proyecto utiliza Groq como proveedor del modelo de lenguaje, mediante el SDK oficial de OpenAI y la API compatible con Chat Completions.

## 1. Tecnologías utilizadas

| Tecnología        | Función                            |
| ----------------- | ---------------------------------- |
| Python 3.13.3     | Lenguaje de programación           |
| Cursor            | Entorno de desarrollo (IDE)        |
| Groq              | Proveedor de inferencia del modelo |
| GPT-OSS 120B      | Modelo de lenguaje                 |
| OpenAI Python SDK | Comunicación con el modelo         |
| python-dotenv     | Gestión de variables de entorno    |
| ddgs              | Búsquedas en Internet              |

## 2. Requisitos previos

Antes de comenzar, necesitamos:

- Python 3.13 o superior.
- Cursor instalado.
- Una cuenta en Groq.
- Una clave API de Groq.
- Conexión a Internet.

### Obtener la API Key

Registrarse en:

[https://console.groq.com/](https://console.groq.com/)

Crear una clave API desde:

[https://console.groq.com/keys](https://console.groq.com/keys)

La API Key permite que nuestro programa se autentique con Groq.

**Importante:** la clave API es privada. Nunca debe publicarse en GitHub ni compartirse.

## 3. Estructura del proyecto

```text
mi_agente/
│
├── .venv/                  # Entorno virtual Python
│
├── main.py                 # Punto de entrada del programa
├── agent.py                # Lógica principal del agente
├── tools.py                # Definición y ejecución de herramientas
│
├── .env                    # Variables de entorno y API Key
├── .gitignore              # Archivos excluidos de Git
├── requirements.txt        # Dependencias del proyecto
└── README.md               # Documentación
```

### Responsabilidad de cada archivo

**main.py**

Punto de entrada de la aplicación. Gestiona la interacción con el usuario y utiliza la clase Agent.

**agent.py**

Contiene la clase `Agent`, que gestiona:

- La conexión con el modelo.
- El historial de conversación.
- El envío de mensajes al LLM.
- La recepción de solicitudes de herramientas.
- La ejecución de herramientas.
- El ciclo de razonamiento y respuesta.
- El control de errores y el límite de iteraciones.

**tools.py**

Contiene las herramientas disponibles para el agente:

- Consulta de fecha y hora.
- Calculadora.
- Búsqueda en Internet.

También contiene el catálogo `OPENAI_TOOLS` y la función `ejecutar_herramienta()`.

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
.venv\Scripts\Activate.ps1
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

Ejecutar:

```powershell
pip install openai python-dotenv ddgs
```

### Descripción de las librerías

| Librería      | Descripción                                        |
| ------------- | -------------------------------------------------- |
| openai        | SDK para comunicarse con la API compatible de Groq |
| python-dotenv | Carga variables de entorno desde `.env`            |
| ddgs          | Permite realizar búsquedas web mediante DuckDuckGo |

### Generar requirements.txt

Una vez instaladas las dependencias:

```powershell
pip freeze > requirements.txt
```

Esto genera un listado de las dependencias instaladas y sus versiones.

### Instalar dependencias en otro entorno

```powershell
pip install -r requirements.txt
```

## 6. Configuración de variables de entorno

Crear un archivo llamado `.env` en la raíz del proyecto.

Contenido:

```env
GROQ_API_KEY=tu_clave_api
GROQ_MODEL=openai/gpt-oss-120b
GROQ_BASE_URL=https://api.groq.com/openai/v1
```

Descripción:

| Variable      | Función                         |
| ------------- | ------------------------------- |
| GROQ_API_KEY  | Clave de autenticación de Groq  |
| GROQ_MODEL    | Modelo de lenguaje seleccionado |
| GROQ_BASE_URL | Dirección de la API de Groq     |

El archivo `.env` es leído mediante `python-dotenv`:

```python
from dotenv import load_dotenv

load_dotenv()
```

Para obtener las variables:

```python
import os

api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL")
base_url = os.getenv("GROQ_BASE_URL")
```

### Protección de credenciales

Crear el archivo `.gitignore`:

```gitignore
.env
.venv/
__pycache__/
*.pyc
```

De esta manera evitamos incluir credenciales y archivos innecesarios en Git.

## 7. Configuración del cliente Groq

Utilizamos el SDK de OpenAI para comunicarnos con Groq.

```python
from openai import OpenAI

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url=os.getenv("GROQ_BASE_URL")
)
```

Aunque utilizamos la biblioteca `openai`, las peticiones se dirigen al servidor de Groq gracias a `base_url`.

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

El agente dispone inicialmente de tres herramientas.

### 8.1. Fecha y hora

Función:

```python
obtener_fecha_hora()
```

Utiliza `datetime` para consultar la fecha y hora local del ordenador.

### 8.2. Calculadora

Función:

```python
calcular(operacion, a, b)
```

Operaciones disponibles:

- sumar
- restar
- multiplicar
- dividir

Ejemplo:

```python
calcular("multiplicar", 125, 48)
```

Resultado:

```text
Resultado: 6000
```

### 8.3. Búsqueda web

Función:

```python
buscar_web(consulta)
```

Utiliza `ddgs` para buscar información en Internet.

Devuelve hasta cinco resultados con:

- Título.
- Resumen.
- URL.

## 9. Arquitectura de Tools

Las herramientas se dividen en dos partes:

**A. Implementación Python**

Son funciones reales que ejecutan las operaciones.

**B. Catálogo OPENAI_TOOLS**

Describe las herramientas al modelo para que pueda decidir cuándo utilizarlas y qué argumentos necesita.

Ejemplo simplificado:

```python
{
    "type": "function",
    "function": {
        "name": "calcular",
        "description": "Realiza operaciones matemáticas.",
        "parameters": {
            "type": "object",
            "properties": {
                "operacion": {
                    "type": "string"
                },
                "a": {
                    "type": "number"
                },
                "b": {
                    "type": "number"
                }
            },
            "required": [
                "operacion",
                "a",
                "b"
            ]
        }
    }
}
```

El catálogo informa al modelo, pero no ejecuta las funciones.

La ejecución real corresponde a Python.

## 10. Funcionamiento del agente: Tool Calling

El funcionamiento del agente sigue este ciclo:

1. El usuario envía una pregunta.
2. El agente incorpora la pregunta al historial.
3. Python envía la conversación y el catálogo de herramientas al LLM.
4. El LLM decide si necesita utilizar alguna herramienta.
5. Si necesita una herramienta, devuelve una solicitud `tool_calls`.
6. Python interpreta los argumentos JSON.
7. Python ejecuta la función correspondiente.
8. El resultado se incorpora al historial mediante `role=tool`.
9. El agente vuelve a consultar al LLM.
10. El modelo genera la respuesta definitiva.

### Diagrama de funcionamiento

```text
              USUARIO
                 |
                 v
             main.py
                 |
                 v
              agent.py
                 |
                 v
              GROQ LLM
                 |
          ¿Necesita una Tool?
              /       \
            NO         SÍ
            |           |
            |       tool_calls
            |           |
            |           v
            |     ejecutar_herramienta()
            |           |
            |           v
            |       tools.py
            |           |
            |           v
            |       Resultado
            |           |
            |           v
            |      role=tool
            |           |
            |           v
            |       Volver al LLM
            |           |
            +-----------+
                 |
                 v
          RESPUESTA FINAL
                 |
                 v
              USUARIO
```

### Control de iteraciones

En `agent.py` se define:

```python
MAX_ITERACIONES = 5
```
Tope para que una cadena de herramientas no se quede dando vueltas.

## 11. Ejecutar el proyecto

Activar el entorno virtual:

```powershell
.venv\Scripts\Activate.ps1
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
¿Qué hora es?
```

```text
¿Cuánto es 125 multiplicado por 48?
```

```text
Busca información sobre Symfony 7.
```

Para terminar:

```text
salir
```

## 12. Conceptos de inteligencia artificial aprendidos

| Concepto          | Significado                                                        |
| ----------------- | ------------------------------------------------------------------ |
| LLM               | Modelo de lenguaje que interpreta y genera respuestas              |
| Agent             | Programa que coordina el modelo y las herramientas                 |
| Tool              | Función externa que el agente puede utilizar                       |
| Tool Calling      | Mecanismo por el que el modelo solicita ejecutar una herramienta   |
| Tool Execution    | Ejecución real de la función por Python                            |
| Tool Response     | Resultado devuelto al modelo                                       |
| System Prompt     | Instrucciones que definen el comportamiento del agente             |
| Context / History | Historial de mensajes de la conversación                           |
| JSON Arguments    | Parámetros que el modelo proporciona para ejecutar una herramienta |

## 13. Estado actual del proyecto

### Funcionalidades implementadas

- [x] Entorno virtual Python.
- [x] Conexión con Groq.
- [x] Configuración mediante `.env`.
- [x] Comunicación con GPT-OSS 120B.
- [x] Conversación con el usuario.
- [x] Historial de mensajes.
- [x] Definición de herramientas.
- [x] Calculadora.
- [x] Consulta de fecha y hora.
- [x] Búsqueda web.
- [x] Tool Calling.
- [x] Ejecución de herramientas desde Python.
- [x] Devolución de resultados al LLM.
- [x] Control de errores de API.
- [x] Límite de iteraciones.

### Próximas mejoras previstas

- [x] Memoria persistente entre conversaciones.
        Ahora tenemos dos capas:
        - Memoria temporal: self.mensajes, que mantiene los mensajes durante la ejecución.
        - Memoria persistente: memory.py, que guarda y recupera esos mensajes mediante conversation.json.
- [x] Memoria de conocimientos.
        Cómo lo vamos a construir
            El proceso tendrá cuatro fases:
            1. Almacenamiento estructurado: crear knowledge.json.
            2. Extracción: utilizar el LLM para identificar información importante.
            3. Recuperación: seleccionar los conocimientos relevantes para cada pregunta.
            4. Integración: incorporar esos conocimientos al contexto del agente.
            Lo haremos progresivamente, conservando la memoria conversacional que ya funciona.
- [] Memoria inteligente y recuperación semántica
        Nivel 1. Hecho Recuperación por palabras clave
        Nivel 2. Recuperación por intención
                 Utiliza el LLM para identificar qué información necesita el usuario.
                 preguntar()
                        |
                        v
                    recuperar_conocimientos()
                        |
                        v
                    identificar_intencion()
                        |
                        v
                    Groq interpreta la pregunta
                        |
                        v
                    Devuelve una categoría
                        |
                        v
                    Python busca en knowledge.json 
                    De esta forma usando la memoria evitamos que el modelo invente.

                    Pregunta del usuario
                            |
                            v
                    recuperar_conocimientos()
                            |
                            v
                    identificar_intencion()
                            |
                            v
                    Groq devuelve una categoría
                            |
                            v
                    Python valida la categoría
                            |
                            v
                    Busca en knowledge.json
                            |
                            v
                    Devuelve los conocimientos
                    Podemos empezar almacenando los vectores en JSON, sin incorporar todavía una base de datos vectorial.
                1. Sustituir la búsqueda basada exclusivamente en palabras clave por una clasificación de intención mediante el LLM.
                2. Identificar las categorías de conocimiento que necesita cada consulta.
                3. Distinguir entre categorías válidas y la categoría ninguna.
                4. Mantener el funcionamiento de las herramientas cuando no hay conocimientos que recuperar.
        Nivel 3. Búsqueda semántica con embeddings
                 Compara representaciones numéricas de preguntas y conocimientos para encontrar similitudes de significado.
                 Pregunta del usuario
                    a) Convertimos la pregunta en un vector numérico (embedding)
                    b) Comparamos su significado con los conocimientos almacenados
                    c) Recuperamos los conocimientos más relevantes
                Utilizar sentence-transformers con un modelo de embeddings ejecutado localmente.
                Ventajas:
                - No necesitas créditos de OpenAI.
                - No necesitas utilizar Groq para generar embeddings.
                - Los vectores se calculan en tu propio equipo.
                - Podemos mantener Groq como proveedor del LLM.
                3.1 Metodo por similitud semantica: Ordena los conocimientos según su parecido en la consulta.
                3.2 Metodo poir intención: Identifica la categoría que busca el usuario
                3.3 Metodo híbrido: Los dos

                La arquitectura de memoria ya dispone de tres niveles:
                    Nivel 1. Recuperación por intención
                    Implementado
                    identificar_intencion()

                    Identifica la categoría que busca el usuario.

                    Nivel 2. Recuperación semántica
                    Implementado
                    buscar_conocimientos_semanticos()

                    Compara vectores mediante similitud coseno.

                    Nivel 3. Recuperación híbrida
                    Implementado y probado
                    buscar_conocimientos_hibridos()

                    Combina categorías y similitud para ordenar los resultados.

- [ ] Incorporar nuevas herramientas.
- [ ] Añadir validación de argumentos.
- [ ] Incorporar registro de actividad (logging).
- [ ] Separar configuración y lógica del agente.
- [ ] Añadir pruebas unitarias.
- [ ] Implementar una arquitectura más avanzada de agentes.

## 14. Consideraciones de seguridad

- No publicar nunca el archivo `.env`.
- No mostrar la clave API en los registros.
- Validar los argumentos recibidos del modelo.
- Limitar las operaciones que pueden ejecutar las herramientas.
- Controlar los errores devueltos por servicios externos.
- No ejecutar código arbitrario generado por el LLM.

---

## Referencias

- Cursor: [https://cursor.com/](https://cursor.com/)
- Python: [https://www.python.org/](https://www.python.org/)
- Groq Console: [https://console.groq.com/](https://console.groq.com/)
- Groq API Documentation: [https://console.groq.com/docs](https://console.groq.com/docs)
- OpenAI Python SDK: [https://github.com/openai/openai-python](https://github.com/openai/openai-python)
- python-dotenv: [https://pypi.org/project/python-dotenv/](https://pypi.org/project/python-dotenv/)
- ddgs: [https://pypi.org/project/ddgs/](https://pypi.org/project/ddgs/)

---

**Proyecto:** mi_agente

**Lenguaje:** Python 3.13.3

**Proveedor LLM:** Groq

**Modelo:** GPT-OSS 120B

**API:** Chat Completions

**Estado:** Primera versión funcional con Tool Calling.
