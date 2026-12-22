# quickStart --- Instalación y ejecución de `mi_agente`

Guía para preparar el proyecto en Windows usando PowerShell.

## 1. Requisitos

**Qué vamos a hacer**

Comprobar que el equipo dispone de Python y de acceso al proyecto.

**Para qué sirve**

Para poder crear el entorno virtual e instalar las dependencias.

**Cómo se hace**

-   Windows y PowerShell.
-   Python 3.13.x (la versión utilizada durante el desarrollo fue Python
    3.13.3).
-   Carpeta del proyecto `mi_agente`.
-   Una clave de API de Groq.

Comprueba Python:

``` powershell
py --version
```

## 2. Entrar en la carpeta del proyecto

``` powershell
cd C:\Users\ipalomon\Documents\mi_agente
```

Si has guardado el proyecto en otra ubicación, utiliza esa ruta.

## 3. Crear el entorno virtual

**Qué vamos a hacer**

Crear un entorno Python aislado para el proyecto.

**Para qué sirve**

Para instalar sus librerías sin interferir con otros proyectos de
Python.

**Cómo se hace**

``` powershell
py -m venv .venv
```

## 4. Activar el entorno virtual

``` powershell
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación por la política de ejecución, puedes
habilitarla solo para la sesión actual:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Y volver a ejecutar:

``` powershell
.\.venv\Scripts\Activate.ps1
```

Comprueba que aparece `(.venv)` al principio de la línea de PowerShell.

## 5. Actualizar pip e instalar dependencias

**Qué vamos a hacer**

Instalar las librerías declaradas por el proyecto.

**Para qué sirve**

Para disponer del SDK del LLM, la lectura del fichero de configuración,
las búsquedas web y los modelos de embeddings.

**Cómo se hace**

``` powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Si `requirements.txt` no existe, no inventes una lista de versiones:
revisa las dependencias declaradas por el proyecto antes de continuar.

## 6. Configurar las variables de entorno

**Qué vamos a hacer**

Configurar la conexión con el proveedor del modelo sin escribir credenciales
directamente en el código.

**Para qué sirve**

Para que el agente pueda autenticarse y seleccionar el modelo.

**Cómo se hace**

Crea un fichero `.env` en la raíz del proyecto con esta estructura:

``` dotenv
LLM_API_KEY=TU_CLAVE_API
LLM_BASE_URL=URL_BASE_DEL_PROVEEDOR
LLM_MODEL=openai/gpt-oss-120b
```

Sustituye los valores de ejemplo por los datos vigentes de tu cuenta y
proveedor. No compartas la clave ni la subas a GitHub.

Asegúrate de que `.env` está incluido en `.gitignore`.

## 7. Ejecutar el agente

**Qué vamos a hacer**

Iniciar el programa desde el entorno virtual.

**Para qué sirve**

Para comprobar que la configuración y las dependencias están instaladas
correctamente.

**Cómo se hace**

``` powershell
python main.py
```

Escribe una consulta cuando aparezca el mensaje de inicio. Para
terminar, utiliza:

``` text
salir
```

## 8. Comprobaciones iniciales

Prueba consultas sencillas:

``` text
Hola
¿Cuánto es 25 * 4?
¿Qué hora es en Europe/Madrid?
¿Qué lenguaje utilizo?
```

Estas consultas permiten comprobar, respectivamente, la conversación, la
herramienta de cálculo, la fecha y hora, y la recuperación de memoria.

La primera ejecución del modelo de embeddings puede tardar más porque
puede necesitar descargar los pesos del modelo.

## 9. Estructura esperada

``` text
mi_agente/
├── .venv/
├── data/
│   ├── conversation.json
│   └── knowledge.json
├── .env
├── .gitignore
├── agent.py
├── main.py
├── memory.py
├── tools.py
└── requirements.txt
```

Los ficheros de datos pueden crearse durante la ejecución si todavía no
existen.

## 10. Flujo rápido de instalación

``` mermaid
flowchart TD
    A[Instalar Python] --> B[Abrir PowerShell]
    B --> C[Entrar en mi_agente]
    C --> D[Crear .venv]
    D --> E[Activar .venv]
    E --> F[Instalar requirements.txt]
    F --> G[Configurar .env]
    G --> H[Ejecutar python main.py]
    H --> I[Probar el agente]
```

## 11. Problemas habituales

-   **`py` no se reconoce:** instala Python y comprueba que el lanzador
    de Python está disponible.
-   **No se activa `.venv`:** revisa la política de ejecución de
    PowerShell y aplica el cambio temporal indicado en el paso 4.
-   **No encuentra una librería:** confirma que `.venv` está activo y
    vuelve a ejecutar `pip install -r requirements.txt`.
-   **Error de autenticación o modelo:** revisa `LLM_API_KEY`,
    `LLM_BASE_URL` y `LLM_MODEL`; no publiques la clave.
-   **Error al recuperar embeddings:** comprueba que las dependencias
    están instaladas y que el equipo puede descargar el modelo la
    primera vez.
-   **La aplicación no encuentra un fichero de datos:** comprueba que se
    ejecuta desde la carpeta raíz del proyecto y que el código crea la
    carpeta `data` cuando sea necesario.
