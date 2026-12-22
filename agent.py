"""Bucle del agente: el modelo decide y Python ejecuta.

El modelo no llama a las funciones. Si necesita una, devuelve tool_calls
(nombre, argumentos JSON e id). Este módulo ejecuta la función, guarda el
resultado como mensaje role=tool y vuelve a preguntar al modelo hasta que
responda con texto.
"""

import json
import logging
import os
import uuid
from urllib.parse import urlparse

from dotenv import load_dotenv
from openai import APIError, OpenAI

from memory import Memory
from skills import format_skills_catalog
from tools import OPENAI_TOOLS, execute_tool

load_dotenv()

logger = logging.getLogger(__name__)

# Categorías válidas para la memoria de conocimientos.
VALID_CATEGORIES = frozenset(
    {"proyecto", "tecnologia", "proveedor", "herramienta", "preferencia", "objetivo"}
)

# Tope para que una cadena de herramientas no se quede dando vueltas.
MAX_ITERATIONS = 5


_INSTRUCTIONS = (
    "Eres un asistente que responde en español. "
    # MODIFICADO: obligamos a utilizar la calculadora.
    "Siempre que el usuario solicite una operación matemática, "
    "debes utilizar obligatoriamente la herramienta calculate. "
    "Esto incluye operaciones sencillas como 2*3, 5+4 o 10/2, "
    "aunque puedas resolverlas mentalmente. "
    "No calcules el resultado por tu cuenta. "
    "Utiliza get_datetime cuando necesites consultar "
    "la fecha o la hora actual. "
    "Utiliza search_web cuando necesites información actual de Internet. "
    "Esa herramienta devuelve títulos, enlaces y fragmentos; no abre las páginas. "
    "Cuando ya tengas resultados útiles, responde con ellos y no repitas "
    "una búsqueda equivalente. "
    "Cuando recibas el resultado de una herramienta, "
    "utilízalo para redactar la respuesta al usuario. "
    "Si una herramienta devuelve un error, explícalo "
    "y no inventes el resultado. "
    "Si no necesitas ninguna herramienta, responde directamente."
)


_MEMORY_INSTRUCTIONS = """
Eres un sistema especializado en identificar conocimientos
útiles para futuras conversaciones.

Analiza el mensaje del usuario y extrae únicamente información
concreta, relevante y potencialmente útil a largo plazo.

REGLAS GENERALES:

1. No guardes saludos, preguntas puntuales ni conversaciones triviales.
2. No guardes información temporal o que pierda utilidad rápidamente.
3. No guardes contraseñas, API keys, credenciales ni datos sensibles.
4. No inventes información ni deduzcas datos que el usuario no haya indicado.
5. Evita conocimientos demasiado genéricos o poco descriptivos.
6. No repitas información que ya esté incluida en otro conocimiento.
7. Conserva los detalles que aporten información nueva y significativa.

CRITERIOS POR CATEGORÍA:

- proyecto:
  Proyectos concretos en los que trabaja el usuario.
  Incluye su finalidad y tecnología principal cuando sea relevante.
  Ejemplo: "Desarrollo de un agente IA en Python".

- tecnologia:
  Lenguajes, versiones, plataformas y tecnologías concretas que el
  usuario utiliza, va a utilizar o está aprendiendo, aunque todavía
  no los domine.
  Ejemplos: "Python 3.13"; "Aprende a programar en Rust".

- herramienta:
  Herramientas, editores, librerías y frameworks que el usuario
  utiliza o está aprendiendo a usar, aunque todavía no los domine.
  Ejemplos: "Cursor como editor de desarrollo"; "Aprende a usar Neovim".

- proveedor:
  Proveedores de modelos de lenguaje o servicios de IA.
  Ejemplo: "Groq como proveedor de LLM".

- preferencia:
  Preferencias estables expresadas por el usuario.

- objetivo:
  Objetivos o metas generales de aprendizaje o decisiones importantes.
  No guardes aquí un lenguaje, herramienta o tecnología concreta que
  está aprendiendo o quiere aprender: eso pertenece a tecnologia o
  herramienta. Ejemplo: "Aprender a construir un agente de IA".

REGLAS PARA EVITAR REDUNDANCIAS:

- No conviertas una frase en varios conocimientos si no aporta
  información independiente.
- No guardes "Agente IA" si ya puedes expresar el conocimiento
  de forma más completa como "Desarrollo de un agente IA en Python".
- No guardes frases conversacionales como
  "Utilizo Groq como proveedor LLM".
  Normaliza el conocimiento como "Groq como proveedor de LLM".
- No guardes una tecnología por separado si no aporta
  información adicional respecto a un conocimiento existente.
- Prioriza descripciones concretas frente a palabras aisladas.

FORMATO DE RESPUESTA:

Devuelve exclusivamente un JSON válido, sin explicaciones,
sin Markdown y sin bloques de código.

La estructura debe ser:

{
    "knowledge_items": [
        {
            "category": "proyecto",
            "content": "Descripción concreta del conocimiento"
        }
    ]
}

Si no existe información relevante, devuelve:

{
    "knowledge_items": []
}
"""


def _build_system_prompt() -> str:
    """Añade al prompt de sistema el catálogo de habilidades disponibles."""
    catalog = format_skills_catalog()
    if not catalog:
        return _INSTRUCTIONS
    return (
        _INSTRUCTIONS
        + "\n\nHABILIDADES (SKILLS) DISPONIBLES:\n"
        + catalog
        + "\n\nSi la petición del usuario encaja con la descripción de una habilidad, "
        "llama primero a la herramienta load_skill con su nombre exacto y sigue "
        "sus instrucciones antes de responder. Si ninguna encaja, no uses load_skill."
    )


class Agent:
    def __init__(self, client: OpenAI | None = None, model: str | None = None) -> None:

        # CONEXIÓN CON EL PROVEEDOR COMPATIBLE CON OPENAI
        # Las variables LLM_* de .env configuran la conexion; base_url y
        # modelo pueden apuntar a Groq u otro proveedor compatible.
        self.client = client or self._build_client()
        self.model = model or os.getenv("LLM_MODEL")
        self.memory = Memory()
        self.messages: list[dict] = [
            {"role": "system", "content": _build_system_prompt()}
        ]

    @staticmethod
    def _build_client() -> OpenAI:
        """Crea el cliente y añade la sesión que exige OpenCode Go."""
        base_url = os.getenv("LLM_BASE_URL")
        default_headers: dict[str, str] = {}

        hostname = (urlparse(base_url).hostname or "").lower() if base_url else ""
        if hostname == "opencode.ai" or hostname.endswith(".opencode.ai"):
            # OpenCode Zen Go exige x-opencode-session en cada petición.
            # Un ID estable por conversación permite su enrutado y caché.
            session_id = os.getenv("OPENCODE_SESSION_ID") or str(uuid.uuid4())
            default_headers["x-opencode-session"] = session_id

        return OpenAI(
            api_key=os.getenv("LLM_API_KEY"),
            base_url=base_url,
            default_headers=default_headers,
        )

    def ask(self, text: str) -> str:
        """Gestiona la pregunta y utiliza la memoria persistente."""

        # 1. Añadimos el mensaje del usuario al historial.
        self.messages.append({"role": "user", "content": text})

        # 2. Identificamos nuevos conocimientos en el mensaje.
        #    Si la llamada de memoria falla, seguimos respondiendo sin ellos.
        try:
            new_knowledge_items = self.identify_knowledge(text)
        except APIError as exc:
            logger.warning("No se pudo actualizar la memoria: %s", exc)
            new_knowledge_items = []

        # 3. Guardamos los conocimientos identificados.
        for knowledge_item in new_knowledge_items:
            self.memory.save_knowledge_item(
                category=knowledge_item["category"], content=knowledge_item["content"]
            )

        # 4. Identificamos las categorías necesarias.
        try:
            result = self.identify_intent(text)
        except APIError as exc:
            logger.warning("No se pudo identificar la intención de memoria: %s", exc)
            result = {"status": "unavailable", "categories": []}

        # 5. Recuperamos conocimientos de todas las categorías.
        knowledge_items = []

        if result["status"] == "ok":
            categories = result["categories"]

            knowledge_items = self.memory.search_knowledge_by_categories(
                query=text,
                categories=categories,
                limit_per_category=1,
                threshold=0.20,
            )

        logger.debug("Intención de memoria: %s", result)
        logger.debug("Conocimientos recuperados: %d", len(knowledge_items))

        # 6. Creamos una copia temporal del historial.
        original_messages = self.messages
        temporary_messages = self.messages.copy()

        # 7. Incorporamos los conocimientos a la copia temporal.
        if knowledge_items:
            context = "\n".join(
                f"- {knowledge_item['category']}: {knowledge_item['content']}"
                for knowledge_item in knowledge_items
            )

            temporary_messages.insert(
                1,
                {
                    "role": "system",
                    "content": (
                        "Información relevante recuperada de tu memoria:\n"
                        f"{context}\n\n"
                        "Utiliza esta información únicamente cuando "
                        "sea relevante para responder al usuario."
                    ),
                },
            )

        # 8. Ejecutamos el ciclo normal del agente y restauramos el historial.
        try:
            self.messages = temporary_messages
            response = self._loop()
        except APIError as exc:
            logger.warning("No se pudo contactar con el modelo: %s", exc)
            response = f"No se pudo contactar con el modelo: {exc}"
        finally:
            self.messages = original_messages

        # 9. Añadimos la respuesta y guardamos la conversación una sola vez.
        self.messages.append({"role": "assistant", "content": response})
        self.memory.save_conversation(self.messages[1:])

        return response

    def _loop(self) -> str:
        """Una iteración = una llamada al modelo, más las herramientas que pida.

        La última iteración no ofrece herramientas: el modelo redacta la
        respuesta con los resultados ya obtenidos. Si repite la misma
        llamada, se reutiliza el resultado y no se vuelve a ejecutar.
        """
        cache: dict[str, str] = {}

        for index in range(MAX_ITERATIONS):
            is_last = index == MAX_ITERATIONS - 1
            logger.debug(
                "Llamada %d/%d al modelo con %d mensajes",
                index + 1,
                MAX_ITERATIONS,
                len(self.messages),
            )

            params = {
                "model": self.model,
                "messages": self.messages,
            }
            if not is_last:
                params["tools"] = OPENAI_TOOLS
                params["tool_choice"] = "auto"

            response = self.client.chat.completions.create(**params)
            message = response.choices[0].message

            logger.debug(
                "Tool calls recibidas: %s",
                [tool_call.function.name for tool_call in message.tool_calls or []],
            )
            logger.debug("Contenido recibido: %d caracteres", len(message.content or ""))

            # Sin tool_calls el modelo ya tiene la respuesta final.
            if not message.tool_calls:
                text = message.content or ""
                self.messages.append({"role": "assistant", "content": text})
                return text

            # Hay que conservar la petición (con sus ids) antes de los resultados.
            # Si no, la API rechaza los mensajes role=tool por no tener pareja.
            self.messages.append(message.model_dump(exclude_none=True))

            for tool_call in message.tool_calls:
                self.messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": self._run_tool_call(tool_call, cache),
                    }
                )

        notice = "Se alcanzó el límite de herramientas sin una respuesta final."
        self.messages.append({"role": "assistant", "content": notice})

        return notice

    def _call_key(self, name: str, arguments: dict) -> str:
        """Identifica una llamada aunque cambien espacios o mayúsculas."""
        normalized = {}
        for key in sorted(arguments):
            value = arguments[key]
            if isinstance(value, str):
                value = " ".join(value.split()).casefold()
            normalized[key] = value
        return json.dumps(
            {"name": name, "arguments": normalized},
            sort_keys=True,
            ensure_ascii=False,
        )

    def _run_tool_call(self, tool_call, cache: dict[str, str] | None = None) -> str:
        """Traduce una tool_call del modelo en una llamada local."""

        name = tool_call.function.name
        raw = tool_call.function.arguments or "{}"

        try:
            arguments = json.loads(raw)
        except json.JSONDecodeError:
            return "Error: los argumentos no son JSON válido."

        if not isinstance(arguments, dict):
            return "Error: los argumentos deben ser un objeto JSON."

        key = self._call_key(name, arguments)
        if cache is not None and key in cache:
            logger.info("Herramienta %s reutilizada de la caché", name)
            logger.debug("Argumentos: %s", arguments)
            return cache[key]

        # Registrar qué ha decidido ejecutar el modelo, sin volcar el historial.
        logger.info("Ejecutando herramienta %s", name)
        logger.debug("Argumentos: %s", arguments)

        result = execute_tool(name, arguments)

        logger.debug("Resultado de %s: %d caracteres", name, len(result))

        if cache is not None:
            cache[key] = result

        return result

    def identify_knowledge(self, message: str) -> list[dict]:
        """Identifica conocimientos relevantes en un mensaje del usuario."""

        # Enviamos una petición independiente al modelo.
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": _MEMORY_INSTRUCTIONS},
                {"role": "user", "content": message},
            ],
        )

        # Recuperamos el contenido devuelto por el modelo.
        content = response.choices[0].message.content or ""

        try:
            # Convertimos el JSON de texto a un diccionario Python.
            data = json.loads(content)
        except json.JSONDecodeError:
            logger.warning("JSON no válido al identificar conocimientos.")
            return []

        if not isinstance(data, dict):
            return []

        knowledge_items = data.get("knowledge_items", [])

        # Comprobamos que el resultado tenga la estructura esperada.
        if not isinstance(knowledge_items, list):
            return []

        result = []

        for knowledge_item in knowledge_items:
            if not isinstance(knowledge_item, dict):
                continue

            category = knowledge_item.get("category")
            text = knowledge_item.get("content")

            if not (isinstance(category, str) and isinstance(text, str)):
                continue

            category = category.strip().lower()
            text = text.strip()

            # Solo aceptamos categorías que la memoria sabe recuperar.
            if category not in VALID_CATEGORIES or not text:
                continue

            result.append({"category": category, "content": text})

        return result

    def retrieve_knowledge(self, query: str) -> list[dict]:
        """Recupera conocimientos según la intención de la consulta."""

        try:
            result = self.identify_intent(query)
        except APIError as exc:
            logger.warning("No se pudo identificar la intención de memoria: %s", exc)
            return []

        if result["status"] != "ok":
            logger.debug("Intención de memoria: %s", result)
            return []

        return self.memory.search_knowledge_by_categories(
            query=query,
            categories=result["categories"],
            limit_per_category=1,
            threshold=0.20,
        )

    def identify_intent(self, query: str) -> dict:
        """Identifica las categorías de conocimiento necesarias."""

        instructions = """
        Analiza el mensaje del usuario (pregunta o afirmación) y determina
        qué categorías de información almacenada en su memoria están
        relacionadas con él.

        IMPORTANTE:

        No debes clasificar el tema general del mensaje.
        Debes identificar exclusivamente si contiene o pide información
        previamente almacenada sobre el usuario.

        Categorías permitidas y qué significa cada una:

        - proyecto: hechos sobre lo que el usuario está construyendo
        (qué es su proyecto, en qué trabaja, cómo se llama).
        - tecnologia: lenguajes, versiones, plataformas y tecnologías
        concretas que usa, va a usar o está aprendiendo.
        - proveedor: empresa, servicio, API o plataforma que le proporciona
        su modelo de lenguaje. Incluye preguntas sobre "servicio", "LLM",
        "quién me lo da" o "de dónde viene" aunque no digan "proveedor".
        - herramienta: editores, librerías, frameworks o utilidades que
        usa, va a usar o está aprendiendo a usar.
        - preferencia: gustos o la forma en que prefiere recibir respuestas.
        - objetivo: metas, propósitos o áreas generales de aprendizaje
        que quiere lograr, sin un lenguaje, herramienta o tecnología
        concreta como objeto. No es lo mismo que proyecto: si preguntan
        por su meta u objetivo, elige solo objetivo aunque mencionen la
        palabra "proyecto". Si preguntan por un lenguaje o tecnología
        concreta que está aprendiendo, elige tecnologia, no objetivo.

        Puedes seleccionar una o varias categorías.

        CRITERIOS:

        1. Selecciona una categoría cuando el mensaje contenga o pida
        información almacenada sobre el usuario.

        2. No selecciones categorías por una simple relación temática ni
        porque una palabra coincida con el nombre de una categoría.
        Selecciona la categoría del dato que se pide o se menciona: si
        habla de un lenguaje, una tecnología o una herramienta concreta,
        elige tecnologia o herramienta aunque diga "aprender".

        3. El mensaje puede ser una pregunta o una afirmación. Si es una
        afirmación que aporta un dato concreto sobre el usuario (por
        ejemplo, "estoy aprendiendo Rust" o "uso Postgres"), selecciona
        la categoría de ese dato aunque no sea una pregunta.

        4. Si el usuario pregunta por su propio proyecto, tecnologías,
        proveedores, herramientas, preferencias u objetivos, selecciona
        únicamente las categorías de los datos que necesita la respuesta.
        No añadas categorías extra por contexto.

        5. Las preguntas generales sobre cualquier materia no necesitan
        recuperar la memoria del usuario.

        6. Si el mensaje pide o relaciona explícitamente varias áreas de
        información almacenada, selecciona todas las áreas necesarias.

        7. Si puedes responder sin consultar información almacenada
        sobre el usuario y el mensaje no aporta datos que encajen en las
        categorías, devuelve una lista vacía.

        EJEMPLOS:

        Pregunta: ¿Qué lenguaje de programación estoy utilizando?
        Respuesta: {"categories": ["tecnologia"]}

        Pregunta: ¿Cuál es mi proyecto?
        Respuesta: {"categories": ["proyecto"]}

        Pregunta: ¿Qué empresa proporciona mi modelo de lenguaje?
        Respuesta: {"categories": ["proveedor"]}

        Pregunta: ¿Quién me suministra el modelo de lenguaje?
        Respuesta: {"categories": ["proveedor"]}

        Pregunta: ¿Qué servicio de inteligencia artificial estoy usando?
        Respuesta: {"categories": ["proveedor"]}

        Pregunta: ¿Qué meta quiero alcanzar con mi proyecto?
        Respuesta: {"categories": ["objetivo"]}

        Pregunta: ¿Cuál es mi meta de aprendizaje?
        Respuesta: {"categories": ["objetivo"]}

        Pregunta: ¿Qué lenguaje de programación quiero aprender?
        Respuesta: {"categories": ["tecnologia"]}

        Pregunta: ¿Qué tecnología estoy aprendiendo?
        Respuesta: {"categories": ["tecnologia"]}

        Mensaje: Estoy aprendiendo a programar en Rust.
        Respuesta: {"categories": ["tecnologia"]}

        Mensaje: Estoy usando Neovim como editor de código.
        Respuesta: {"categories": ["herramienta"]}

        Pregunta: ¿Cómo se relacionan mi proyecto, Python y Groq?
        Respuesta: {"categories": ["proyecto", "tecnologia", "proveedor"]}

        Pregunta: ¿Qué presupuesto necesito para construir una casa?
        Respuesta: {"categories": []}

        Pregunta: ¿Cómo se construye una casa?
        Respuesta: {"categories": []}

        Pregunta: ¿Qué herramientas puedo utilizar para desarrollar
        un agente de inteligencia artificial?
        Respuesta: {"categories": []}

        Pregunta: ¿Qué herramientas estoy utilizando actualmente
        en mi agente?
        Respuesta: {"categories": ["herramienta"]}

        Pregunta: ¿Qué quiero aprender para mejorar la memoria de mi agente?
        Respuesta: {"categories": ["objetivo"]}

        Pregunta: ¿Qué hora es?
        Respuesta: {"categories": []}

        FORMATO DE RESPUESTA:

        Devuelve exclusivamente un JSON válido con esta estructura:

        {"categories": ["proyecto", "tecnologia"]}

        No utilices bloques Markdown ni delimitadores de código.
        No inventes categorías ni devuelvas explicaciones.
        """

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": query},
            ],
        )

        content = response.choices[0].message.content or ""

        try:
            data = json.loads(content)

            if not isinstance(data, dict):
                return {"status": "invalid_response", "categories": []}

            categories = data.get("categories")

            if not isinstance(categories, list):
                return {"status": "invalid_response", "categories": []}

            normalized_categories = []

            for category in categories:
                if not isinstance(category, str):
                    return {"status": "invalid_response", "categories": []}

                category = category.strip().lower()

                if category not in VALID_CATEGORIES:
                    return {"status": "invalid_response", "categories": []}

                if category not in normalized_categories:
                    normalized_categories.append(category)

            if not normalized_categories:
                return {"status": "none", "categories": []}

            return {"status": "ok", "categories": normalized_categories}

        except json.JSONDecodeError:
            logger.warning("JSON no válido al identificar la intención.")
            return {"status": "invalid_json", "categories": []}
