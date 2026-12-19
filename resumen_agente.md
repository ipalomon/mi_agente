# Resumen del proyecto `mi_agente`

## 1. Objetivo del proyecto

**Qué vamos a hacer**

Construir un agente de IA en Python que pueda conversar, utilizar
herramientas y conservar conocimientos útiles entre sesiones.

**Para qué sirve**

Para disponer de un agente capaz de responder preguntas, ejecutar
acciones concretas y recuperar información aprendida anteriormente sin
depender de un historial conversacional enorme.

**Cómo se hace**

Se combina un modelo LLM conectado mediante una API compatible con
OpenAI, un sistema de herramientas, una memoria persistente en JSON y
recuperación semántica mediante embeddings.

## 2. Entorno y tecnologías

**Qué vamos a hacer**

Preparar el entorno de desarrollo y conectar el agente con un proveedor
de modelos.

**Para qué sirve**

Para ejecutar el proyecto de forma aislada y poder cambiar la
configuración del proveedor sin modificar la lógica principal.

**Cómo se hace**

-   Python 3.13.3.
-   Entorno virtual `.venv`.
-   SDK `openai`, utilizado con la API compatible de Groq.
-   `python-dotenv` para leer variables del fichero `.env`.
-   Modelo configurado mediante `GROQ_MODEL`, actualmente
    `openai/gpt-oss-120b`.
-   Dirección del servicio mediante `GROQ_BASE_URL`.
-   Clave mediante `GROQ_API_KEY`; debe mantenerse privada y fuera del
    repositorio.

## 3. Estructura funcional

**Qué vamos a hacer**

Separar las responsabilidades principales del agente.

**Para qué sirve**

Para que cada módulo tenga una función concreta y el proyecto sea más
fácil de mantener.

**Cómo se hace**

-   `agent.py`: coordina la conversación, la memoria y las llamadas a
    herramientas.
-   `memory.py`: guarda, carga y recupera conocimientos e historial.
-   `tools.py`: contiene las herramientas disponibles.
-   `data/knowledge.json`: almacena los conocimientos persistentes.
-   `data/conversation.json`: guarda el historial de conversación de la
    sesión.
-   `.env`: contiene la configuración privada.
-   `requirements.txt`: declara las dependencias del proyecto.

## 4. Conexión con el LLM

**Qué vamos a hacer**

Conectar el agente con Groq mediante el cliente `OpenAI`.

**Para qué sirve**

Para enviar mensajes al modelo y recibir respuestas o solicitudes de
ejecución de herramientas.

**Cómo se hace**

El cliente utiliza `GROQ_API_KEY` y `GROQ_BASE_URL`. El modelo se
obtiene de `GROQ_MODEL`. Las llamadas se realizan mediante
`client.chat.completions.create()`.

## 5. Herramientas del agente

**Qué vamos a hacer**

Dar al modelo acceso a funciones que puede solicitar cuando las
necesita.

**Para qué sirve**

Para que el agente pueda realizar operaciones concretas en lugar de
limitarse a generar texto.

**Cómo se hace**

Se han definido tres herramientas:

-   `calcular`: evalúa expresiones matemáticas mediante un árbol AST y
    una lista permitida de operaciones; no utiliza `eval`.
-   `fecha_hora`: devuelve fecha y hora, con soporte de zonas horarias
    mediante `ZoneInfo`.
-   `buscar_web`: realiza búsquedas web y devuelve títulos, enlaces y
    fragmentos.

El modelo selecciona las herramientas mediante `tools=OPENAI_TOOLS` y
`tool_choice="auto"`. El agente ejecuta las llamadas y devuelve sus
resultados al modelo.

### Flujo de ejecución de herramientas

```text
┌──────────────────────────────┐
│ Usuario envía una pregunta   │
└──────────────┬───────────────┘
               ▼
┌──────────────────────────────┐
│ LLM analiza la pregunta      │
└──────────────┬───────────────┘
               ▼
        ◇ ¿Necesita una
          herramienta? ◇
          /           \
        No             Sí
        ▼               ▼
┌────────────────┐  ┌──────────────────────┐
│Genera respuesta│  │ Agente ejecuta la    │
└───────┬────────┘  │ herramienta          │
        │           └──────────┬───────────┘
        │                      ▼
        │           ┌──────────────────────┐
        │           │ Añade el resultado   │
        │           │ al contexto          │
        │           └──────────┬───────────┘
        │                      ▼
        │           ┌──────────────────────┐
        │           │ LLM procesa el       │
        │           │ resultado            │
        │           └──────────┬───────────┘
        │                      ▼
        │                ◇ ¿Necesita otra
        │                  herramienta? ◇
        │                  /          \
        │                Sí            No
        │                │              │
        │                └──► Repetir   │
        │                     ejecución│
        │                               │
        └───────────────┬───────────────┘
                        ▼
             ┌──────────────────────┐
             │ Respuesta al usuario │
             └──────────────────────┘
```

## 6. Bucle de orquestación

**Qué vamos a hacer**

Coordinar las respuestas del modelo y la ejecución de herramientas.

**Para qué sirve**

Para permitir que el agente realice varios pasos antes de responder.

**Cómo se hace**

El método `_bucle()` llama al LLM, comprueba si existen solicitudes de
herramientas, las ejecuta y devuelve los resultados al modelo. Se
estableció `MAX_ITERACIONES = 5` como límite de seguridad.

Para mantener la secuencia correcta con Groq, se añade al contexto el
mensaje del asistente que contiene las solicitudes de herramientas antes
de incorporar las respuestas `role: tool`.

**Estado**

Las instrucciones usan el nombre real `fecha_hora` y piden responder con
los fragmentos de `buscar_web` sin repetir una búsqueda equivalente. El
bucle reutiliza el resultado si la misma herramienta vuelve con los
mismos argumentos, y reserva la última iteración para una llamada sin
herramientas, de modo que el modelo redacte la respuesta con lo ya
obtenido.

`buscar_web` sigue devolviendo títulos, enlaces y fragmentos. No abre ni
lee las páginas. Una herramienta de lectura solo se plantea si una
prueba real no puede responderse con esos fragmentos.

## 7. Memoria persistente

**Qué vamos a hacer**

Separar el historial de conversación de los conocimientos que el agente
aprende.

**Para qué sirve**

Para conservar información útil entre ejecuciones sin cargar todo el
historial anterior cada vez que arranca el agente.

**Cómo se hace**

La clase `Memory` trabaja con dos ficheros:

-   `conversation.json`: historial de la sesión.
-   `knowledge.json`: conocimientos persistentes.

Se separaron las operaciones de carga y guardado de conversación y
conocimientos. También se probaron la creación de ficheros, la validez
del JSON y el control de duplicados.

### Flujo de almacenamiento

```text
┌──────────────────────────────┐
│ Mensaje del usuario          │
└──────────────┬───────────────┘
               ▼
┌──────────────────────────────┐
│ Identificar información      │
│ nueva                        │
└──────────────┬───────────────┘
               ▼
       ◇ ¿Hay conocimiento
             útil? ◇
          /          \
        Sí            No
        ▼              │
┌──────────────────┐   │
│ Generar embedding│   │
└─────────┬────────┘   │
          ▼            │
┌──────────────────┐   │
│ Guardar en       │   │
│ knowledge.json   │   │
└─────────┬────────┘   │
          │            │
          └─────┬──────┘
                ▼
┌──────────────────────────────┐
│ Continuar la conversación    │
└──────────────┬───────────────┘
               ▼
┌──────────────────────────────┐
│ Guardar historial de sesión  │
└──────────────────────────────┘
```

## 8. Identificación de nuevos conocimientos

**Qué vamos a hacer**

Detectar información que merece incorporarse a la memoria persistente.

**Para qué sirve**

Para convertir determinados datos aportados durante la conversación en
conocimientos recuperables posteriormente.

**Cómo se hace**

`identificar_conocimientos()` utiliza el modelo para extraer
conocimientos y asignarles categorías. `guardar_conocimiento()` evita
duplicados y genera el embedding correspondiente.

Entre los conocimientos utilizados en las pruebas están:

-   `proyecto`: Desarrollo de un agente IA en Python.
-   `tecnologia`: Python.
-   `proveedor`: Groq como proveedor de LLM.
-   `objetivo`: Aprender a utilizar embeddings para mejorar la memoria
    del agente.

## 9. Recuperación por intención

**Qué vamos a hacer**

Identificar qué categorías de la memoria necesita una pregunta.

**Para qué sirve**

Para recuperar únicamente información personal almacenada que sea
necesaria para responder, evitando introducir recuerdos irrelevantes en
preguntas generales.

**Cómo se hace**

`identificar_intencion()` solicita al LLM un JSON con una lista de
categorías. Las categorías permitidas son `proyecto`, `tecnologia`,
`proveedor`, `herramienta`, `preferencia` y `objetivo`.

El método valida la estructura JSON, los tipos y los nombres de las
categorías. Distingue estos estados:

-   `ok`: se han identificado una o varias categorías.
-   `ninguna`: la pregunta no necesita recuperar memoria.
-   `respuesta_invalida`: la estructura o los datos no son válidos.
-   `json_invalido`: el modelo no ha devuelto JSON válido.

La instrucción principal del clasificador es decidir si necesita
información previamente almacenada sobre el usuario, no clasificar
simplemente el tema general de la pregunta.

### Flujo de clasificación y recuperación

```text
┌──────────────────────────────┐
│ Pregunta del usuario         │
└──────────────┬───────────────┘
               ▼
┌──────────────────────────────┐
│ identificar_intencion()      │
└──────────────┬───────────────┘
               ▼
        ◇ ¿JSON válido? ◇
          /          \
        No            Sí
        ▼              ▼
┌────────────────┐  ◇ ¿Hay categorías? ◇
│ No recuperar   │    /             \
│ memoria        │  No               Sí
└───────┬────────┘  ▼                 ▼
        │    ┌────────────────┐  ┌──────────────────── ┐
        │    │ Continuar sin  │  │ Buscar conocimientos│
        │    │ memoria        │  │ por categorías      │
        │    └───────┬────────┘  └──────────┬───────── ┘
        │            │                      ▼
        │            │           ┌────────────────────┐
        │            │           │ Construir contexto │
        │            │           │ temporal           │
        │            │           └──────────┬─────────┘
        │            │                      │
        └────────────┴──────────────────────┘
                     ▼
          ┌──────────────────────┐
          │ LLM genera respuesta │
          └──────────────────────┘
```

## 10. Embeddings y similitud semántica

**Qué vamos a hacer**

Representar los conocimientos y las consultas como vectores para
comparar su significado.

**Para qué sirve**

Para recuperar información aunque la pregunta no utilice exactamente las
mismas palabras con las que se guardó el conocimiento.

**Cómo se hace**

Se utiliza
`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`, que
genera embeddings de 384 dimensiones. La similitud se calcula con
`util.cos_sim`.

Se añadió una migración para generar embeddings pendientes en
conocimientos antiguos. Las pruebas confirmaron que los cuatro
conocimientos de prueba tenían embeddings de 384 dimensiones.

## 11. Recuperación semántica híbrida

**Qué vamos a hacer**

Combinar la categoría identificada por intención con la similitud
semántica.

**Para qué sirve**

Para priorizar conocimientos de la categoría correcta y permitir
recuperar formulaciones indirectas cuando su similitud no alcanza el
umbral habitual, pero sigue siendo suficiente.

**Cómo se hace**

`buscar_conocimientos_hibridos()`:

1.  Calcula la similitud entre la consulta y los conocimientos que
    tienen embeddings válidos.
2.  Se queda solo con la categoría solicitada y aplica el umbral normal
    de `0.20`. Un conocimiento de otra categoría no entra, aunque su
    similitud sea mayor.
3.  Si esa categoría no tiene ningún resultado por encima de `0.20`,
    aplica un fallback y recupera el mejor conocimiento de esa misma
    categoría si alcanza `0.05`.
4.  Ordena los resultados de la categoría por similitud.

Los umbrales son valores experimentales del proyecto, no valores
universales:

-   `>= 0.20`: recuperación normal.
-   `>= 0.05` y `< 0.20`: posible recuperación indirecta mediante
    fallback.
-   `< 0.05`: no se recupera mediante ese fallback.

`buscar_conocimientos_por_categorias()` coordina la búsqueda para varias
categorías, limita los resultados por categoría y elimina duplicados.

### Flujo de recuperación híbrida

```text
┌──────────────────────────────┐
│ Consulta y categoría         │
└──────────────┬───────────────┘
               ▼
┌──────────────────────────────┐
│ Calcular similitudes         │
└──────────────┬───────────────┘
               ▼
  ◇ ¿Coincidencia de categoría
          ≥ 0.20? ◇
          /        \
        Sí          No
        ▼            ▼
┌────────────────┐  ┌──────────────────────────┐
│ Usar resultados│  │ Buscar la mejor          │
│ normales       │  │ coincidencia de categoría│
└───────┬────────┘  └────────────┬─────────────┘
        │                        ▼
        │                ◇ ¿Similitud ≥ 0.05? ◇
        │                   /           \
        │                 Sí             No
        │                 ▼               ▼
        │       ┌─────────────────┐ ┌─────────────────┐
        │       │ Recuperar con   │ │ No recuperar    │
        │       │ fallback        │ │ conocimiento    │
        │       └────────┬────────┘ └────────┬────────┘
        │                │                   │
        └────────────────┴───────────────────┘
                         ▼
              ┌──────────────────────┐
              │ Devolver resultados  │
              └──────────────────────┘
```

## 12. Contexto temporal y separación del historial

**Qué vamos a hacer**

Incorporar los conocimientos recuperados únicamente al contexto de la
petición actual.

**Para qué sirve**

Para que el modelo pueda utilizar la memoria sin convertir los
resultados recuperados en parte permanente del historial conversacional.

**Cómo se hace**

`preguntar()` crea una copia temporal de los mensajes. Si hay
conocimientos recuperados, los inserta como un mensaje de sistema en esa
copia. Después ejecuta `_bucle()` y restaura el historial original en un
bloque `finally`.

El historial de conversación se guarda por separado; los conocimientos
persistentes permanecen en `knowledge.json`.

## 13. Pruebas realizadas

**Qué vamos a hacer**

Comprobar que la clasificación y la recuperación se comportan
correctamente con preguntas que necesitan memoria y preguntas generales.

**Para qué sirve**

Para verificar que el agente recupera información relevante y no
introduce conocimientos almacenados cuando no hacen falta.

**Cómo se hace**

Se ejecutaron cinco consultas de extremo a extremo:

  -----------------------------------------------------------------------
  Consulta                Resultado de            Comportamiento
                          clasificación           
  ----------------------- ----------------------- -----------------------
  ¿Cuál es mi proyecto?   `proyecto`              Recuperó el proyecto

  ¿Qué lenguaje utilizo?  `tecnologia`            Recuperó Python

  ¿Qué presupuesto        Ninguna                 No recuperó memoria;
  necesito para construir                         utilizó búsqueda y
  una casa?                                       cálculo

  ¿Cómo puedo construir   Ninguna                 Respondió sin recuperar
  una casa?                                       memoria

  ¿Qué quiero aprender?   `objetivo`              Recuperó el objetivo
                                                  relacionado con
                                                  embeddings
  -----------------------------------------------------------------------

Resultado: el clasificador acertó las cinco pruebas realizadas. Esto
valida los casos probados, pero no demuestra que el clasificador sea
perfecto para cualquier consulta.

## 14. Estado actual

**Qué vamos a hacer**

Dejar cerrado el bucle de herramientas y el filtro de la recuperación
híbrida, sin cambiar los umbrales semánticos.

**Para qué sirve**

Para que una cadena de herramientas termine en una respuesta y para que
la memoria recuperada pertenezca a las categorías que la pregunta
necesita.

**Cómo se hace**

-   Las instrucciones nombran `fecha_hora`, `calcular` y `buscar_web`.
    Tras una búsqueda con resultados, el modelo debe responder con los
    fragmentos y no repetir una consulta equivalente.
-   `_bucle()` guarda el resultado de cada llamada por nombre y
    argumentos normalizados. Si el modelo la repite, reutiliza ese
    resultado y no vuelve a ejecutar la herramienta.
-   La última de las `MAX_ITERACIONES` no ofrece herramientas. El modelo
    redacta la respuesta con lo que ya tiene. El aviso de límite solo
    aparece si esa llamada tampoco devuelve texto.
-   `buscar_web` no abre páginas. Leer el contenido enlazado queda fuera
    de este cierre: solo se añadiría si una prueba real no pudiera
    responderse con los fragmentos.
-   `buscar_conocimientos_hibridos()` devuelve únicamente la categoría
    pedida, tanto en el umbral `0.20` como en el respaldo `0.05`. Esos
    dos valores no se han modificado.
-   `recuperar_conocimientos()` usa el mismo camino que `preguntar()`:
    `identificar_intencion()` y `buscar_conocimientos_por_categorias()`.

**Estado conocido:** la clasificación por intención, la recuperación por
categorías y el bucle de herramientas quedan cubiertos por las pruebas
de este cierre. Los umbrales `0.20` y `0.05` siguen siendo experimentales
y no se ajustan hasta revisarlos con más consultas reales.
