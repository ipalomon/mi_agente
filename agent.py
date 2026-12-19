"""Bucle del agente: el modelo decide y Python ejecuta.

El modelo no llama a las funciones. Si necesita una, devuelve tool_calls
(nombre, argumentos JSON e id). Este módulo ejecuta la función, guarda el
resultado como mensaje role=tool y vuelve a preguntar al modelo hasta que
responda con texto.
"""

import json
import os

from dotenv import load_dotenv

load_dotenv()

from openai import APIError, OpenAI

from tools import OPENAI_TOOLS, execute_tool

from memory import Memory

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
  Lenguajes, versiones y tecnologías utilizadas.
  Ejemplo: "Python 3.13".

- herramienta:
  Herramientas, frameworks y librerías utilizadas.
  Ejemplo: "Cursor como editor de desarrollo".

- proveedor:
  Proveedores de modelos de lenguaje o servicios de IA.
  Ejemplo: "Groq como proveedor de LLM".

- preferencia:
  Preferencias estables expresadas por el usuario.

- objetivo:
  Objetivos de aprendizaje o decisiones importantes.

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


class Agent:
    def __init__(self, client: OpenAI | None = None, model: str | None = None) -> None:

        # CONEXIÓN CON GROQ
        # MODIFICADO anteriormente:
        # Se configura la URL de Groq y su clave API.
        # Antes utilizábamos el cliente predeterminado de OpenAI.
        self.client = client or OpenAI(
            api_key=os.getenv("GROQ_API_KEY"),
            base_url=os.getenv("GROQ_BASE_URL"),
        )
        self.model = model or os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
        self.memory = Memory()
        self.messages: list[dict] = [{"role": "system", "content": _INSTRUCTIONS}]

        # Cargamos los conocimientos persistentes.
        self.knowledge_items = self.memory.load_knowledge()

    def ask(self, text: str) -> str:
        """Gestiona la pregunta y utiliza la memoria persistente."""

        # 1. Añadimos el mensaje del usuario al historial.
        self.messages.append({"role": "user", "content": text})

        # 2. Identificamos nuevos conocimientos en el mensaje.
        new_knowledge_items = self.identify_knowledge(text)

        # 3. Guardamos los conocimientos identificados.
        for knowledge_item in new_knowledge_items:
            self.memory.save_knowledge_item(
                category=knowledge_item["category"], content=knowledge_item["content"]
            )

        # 4. Identificamos las categorías necesarias.
        result = self.identify_intent(text)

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

        print("[DEBUG] Categorías identificadas:", result)
        print("[DEBUG] Conocimientos recuperados:", knowledge_items)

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

        # 8. Guardamos el historial sin los mensajes temporales.
        self.memory.save_conversation(self.messages[1:])

        # 9. Ejecutamos el ciclo normal del agente.
        try:
            self.messages = temporary_messages
            response = self._loop()
            print("[DEBUG] Respuesta recibida:", repr(response))

        except APIError as exc:
            response = f"No se pudo contactar con el modelo: {exc}"

        finally:
            # Restauramos siempre el historial permanente.
            self.messages = original_messages

        # 10. Añadimos la respuesta al historial permanente.
        self.messages.append({"role": "assistant", "content": response})

        # 11. Guardamos la conversación completa.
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
            print("\n[DEBUG] Mensajes enviados al modelo:")

            for message in self.messages:
                print(message)

            params = {
                "model": self.model,
                "messages": self.messages,
            }
            if not is_last:
                params["tools"] = OPENAI_TOOLS
                params["tool_choice"] = "auto"

            response = self.client.chat.completions.create(**params)
            message = response.choices[0].message

            print("[DEBUG] Tool calls:", message.tool_calls)
            print("[DEBUG] Contenido:", repr(message.content))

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
            print(f"\n[TOOL] Resultado reutilizado: {name}")
            print(f"[TOOL] Argumentos: {arguments}\n")
            return cache[key]

        # Mostrar qué ha decidido ejecutar el modelo
        print(f"\n[TOOL] Ejecutando: {name}")
        print(f"[TOOL] Argumentos: {arguments}")

        result = execute_tool(name, arguments)

        print(f"[TOOL] Resultado: {result}\n")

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

                if (
                    isinstance(category, str)
                    and isinstance(text, str)
                    and category.strip()
                    and text.strip()
                ):
                    result.append(
                        {"category": category.strip(), "content": text.strip()}
                    )

            return result

        except json.JSONDecodeError:
            print("[MEMORIA] El modelo no ha devuelto un JSON válido.")
            return []

    def save_knowledge(self, message: str) -> None:
        """Identifica y almacena los conocimientos de un mensaje."""

        knowledge_items = self.identify_knowledge(message)

        for knowledge_item in knowledge_items:
            self.memory.save_knowledge_item(
                category=knowledge_item["category"], content=knowledge_item["content"]
            )

            print(
                f"[MEMORIA] Conocimiento guardado: "
                f"{knowledge_item['category']} - "
                f"{knowledge_item['content']}"
            )

        # Actualizamos los conocimientos cargados en memoria.
        self.knowledge_items = self.memory.load_knowledge()
        # print(f"[DEBUG] Conocimientos almacenados: {self.conocimientos}")

    def retrieve_knowledge(self, query: str) -> list[dict]:
        """Recupera conocimientos según la intención de la consulta."""

        result = self.identify_intent(query)

        if result["status"] != "ok":
            print(f"[MEMORIA] Intención: {result}")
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
        Analiza la pregunta del usuario y determina qué categorías de
        información almacenada en su memoria necesita recuperar para responder.

        IMPORTANTE:

        No debes clasificar el tema general de la pregunta.
        Debes identificar exclusivamente si necesita información
        previamente almacenada sobre el usuario.

        Categorías permitidas:

        - proyecto
        - tecnologia
        - proveedor
        - herramienta
        - preferencia
        - objetivo

        Puedes seleccionar una o varias categorías.

        CRITERIOS:

        1. Selecciona una categoría cuando la respuesta dependa
        de información almacenada sobre el usuario.

        2. No selecciones categorías por una simple relación temática.

        3. Las preguntas generales sobre cualquier materia no necesitan
        recuperar la memoria del usuario.

        4. Si el usuario pregunta por su propio proyecto, tecnologías
        utilizadas, proveedores, herramientas, preferencias u objetivos,
        selecciona las categorías correspondientes.

        5. Si la pregunta relaciona explícitamente varias áreas de
        información almacenada, selecciona todas las necesarias.

        6. Si puedes responder sin consultar información almacenada
        sobre el usuario, devuelve una lista vacía.

        EJEMPLOS:

        Pregunta: ¿Qué lenguaje de programación estoy utilizando?
        Respuesta: {"categories": ["tecnologia"]}

        Pregunta: ¿Cuál es mi proyecto?
        Respuesta: {"categories": ["proyecto"]}

        Pregunta: ¿Qué empresa proporciona mi modelo de lenguaje?
        Respuesta: {"categories": ["proveedor"]}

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

            valid_categories = {
                "proyecto",
                "tecnologia",
                "proveedor",
                "herramienta",
                "preferencia",
                "objetivo",
            }

            normalized_categories = []

            for category in categories:
                if not isinstance(category, str):
                    return {"status": "invalid_response", "categories": []}

                category = category.strip().lower()

                if category not in valid_categories:
                    return {"status": "invalid_response", "categories": []}

                if category not in normalized_categories:
                    normalized_categories.append(category)

            if not normalized_categories:
                return {"status": "none", "categories": []}

            return {"status": "ok", "categories": normalized_categories}

        except json.JSONDecodeError:
            print("[MEMORIA] El modelo no ha devuelto un JSON válido.")

            return {"status": "invalid_json", "categories": []}
