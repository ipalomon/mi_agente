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

from tools import OPENAI_TOOLS, ejecutar_herramienta

from memory import Memory

# Tope para que una cadena de herramientas no se quede dando vueltas.
MAX_ITERACIONES = 5


_INSTRUCCIONES = (
    "Eres un asistente que responde en español. "

    # MODIFICADO: obligamos a utilizar la calculadora.
    "Siempre que el usuario solicite una operación matemática, "
    "debes utilizar obligatoriamente la herramienta calcular. "
    "Esto incluye operaciones sencillas como 2*3, 5+4 o 10/2, "
    "aunque puedas resolverlas mentalmente. "
    "No calcules el resultado por tu cuenta. "

    "Utiliza fecha_hora cuando necesites consultar "
    "la fecha o la hora actual. "

    "Utiliza buscar_web cuando necesites información actual de Internet. "
    "Esa herramienta devuelve títulos, enlaces y fragmentos; no abre las páginas. "
    "Cuando ya tengas resultados útiles, responde con ellos y no repitas "
    "una búsqueda equivalente. "

    "Cuando recibas el resultado de una herramienta, "
    "utilízalo para redactar la respuesta al usuario. "

    "Si una herramienta devuelve un error, explícalo "
    "y no inventes el resultado. "

    "Si no necesitas ninguna herramienta, responde directamente."
)



_INSTRUCCIONES_MEMORIA = """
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
    "conocimientos": [
        {
            "categoria": "proyecto",
            "contenido": "Descripción concreta del conocimiento"
        }
    ]
}

Si no existe información relevante, devuelve:

{
    "conocimientos": []
}
"""



class Agent:
    def __init__(
        self,
        client: OpenAI | None = None,
        model: str | None = None
        ) -> None: 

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
        self.mensajes: list[dict] = [{"role": "system", "content": _INSTRUCCIONES}]
        
        # Cargamos los conocimientos persistentes.
        self.conocimientos = self.memory.cargar_conocimientos()


    def preguntar(self, texto: str) -> str:
        """Gestiona la pregunta y utiliza la memoria persistente."""

        # 1. Añadimos el mensaje del usuario al historial.
        self.mensajes.append({
            "role": "user",
            "content": texto
        })

        # 2. Identificamos nuevos conocimientos en el mensaje.
        nuevos_conocimientos = self.identificar_conocimientos(texto)

        # 3. Guardamos los conocimientos identificados.
        for conocimiento in nuevos_conocimientos:
            self.memory.guardar_conocimiento(
                categoria=conocimiento["categoria"],
                contenido=conocimiento["contenido"]
            )

        # 4. Identificamos las categorías necesarias.
        resultado = self.identificar_intencion(texto)

        # 5. Recuperamos conocimientos de todas las categorías.
        conocimientos = []

        if resultado["estado"] == "ok":
            categorias = resultado["categorias"]

            conocimientos = self.memory.buscar_conocimientos_por_categorias(
                consulta=texto,
                categorias=categorias,
                limite_por_categoria=1,
                umbral=0.20
            )

        print("[DEBUG] Categorías identificadas:", resultado)
        print("[DEBUG] Conocimientos recuperados:", conocimientos)

        # 6. Creamos una copia temporal del historial.
        mensajes_originales = self.mensajes
        mensajes_temporales = self.mensajes.copy()

        # 7. Incorporamos los conocimientos a la copia temporal.
        if conocimientos:
            contexto = "\n".join(
                f"- {conocimiento['categoria']}: "
                f"{conocimiento['contenido']}"
                for conocimiento in conocimientos
            )

            mensajes_temporales.insert(1, {
                "role": "system",
                "content": (
                    "Información relevante recuperada de tu memoria:\n"
                    f"{contexto}\n\n"
                    "Utiliza esta información únicamente cuando "
                    "sea relevante para responder al usuario."
                )
            })

        # 8. Guardamos el historial sin los mensajes temporales.
        self.memory.guardar_conversacion(self.mensajes[1:])

        # 9. Ejecutamos el ciclo normal del agente.
        try:
            self.mensajes = mensajes_temporales
            respuesta = self._bucle()
            print("[DEBUG] Respuesta recibida:", repr(respuesta))

        except APIError as exc:
            respuesta = f"No se pudo contactar con el modelo: {exc}"

        finally:
            # Restauramos siempre el historial permanente.
            self.mensajes = mensajes_originales

        # 10. Añadimos la respuesta al historial permanente.
        self.mensajes.append({
            "role": "assistant",
            "content": respuesta
        })

        # 11. Guardamos la conversación completa.
        self.memory.guardar_conversacion(self.mensajes[1:])

        return respuesta

  
    def _bucle(self) -> str:
        """Una iteración = una llamada al modelo, más las herramientas que pida.

        La última iteración no ofrece herramientas: el modelo redacta la
        respuesta con los resultados ya obtenidos. Si repite la misma
        llamada, se reutiliza el resultado y no se vuelve a ejecutar.
        """
        cache: dict[str, str] = {}

        for indice in range(MAX_ITERACIONES):
            ultima = indice == MAX_ITERACIONES - 1
            print("\n[DEBUG] Mensajes enviados al modelo:")

            for mensaje in self.mensajes:
                print(mensaje)

            parametros = {
                "model": self.model,
                "messages": self.mensajes,
            }
            if not ultima:
                parametros["tools"] = OPENAI_TOOLS
                parametros["tool_choice"] = "auto"

            respuesta = self.client.chat.completions.create(**parametros)
            mensaje = respuesta.choices[0].message

            print("[DEBUG] Tool calls:", mensaje.tool_calls)
            print("[DEBUG] Contenido:", repr(mensaje.content))

            # Sin tool_calls el modelo ya tiene la respuesta final.
            if not mensaje.tool_calls:
                texto = mensaje.content or ""
                self.mensajes.append({"role": "assistant", "content": texto})
                return texto

            # Hay que conservar la petición (con sus ids) antes de los resultados.
            # Si no, la API rechaza los mensajes role=tool por no tener pareja.
            self.mensajes.append(mensaje.model_dump(exclude_none=True))

            for llamada in mensaje.tool_calls:
                self.mensajes.append(
                    {
                        "role": "tool",
                        "tool_call_id": llamada.id,
                        "content": self._ejecutar(llamada, cache),
                    }
                )

        aviso = "Se alcanzó el límite de herramientas sin una respuesta final."
        self.mensajes.append({"role": "assistant", "content": aviso})

        return aviso

    def _clave_llamada(self, nombre: str, argumentos: dict) -> str:
        """Identifica una llamada aunque cambien espacios o mayúsculas."""
        normalizados = {}
        for clave in sorted(argumentos):
            valor = argumentos[clave]
            if isinstance(valor, str):
                valor = " ".join(valor.split()).casefold()
            normalizados[clave] = valor
        return json.dumps(
            {"nombre": nombre, "argumentos": normalizados},
            sort_keys=True,
            ensure_ascii=False,
        )

    def _ejecutar(self, llamada, cache: dict[str, str] | None = None) -> str:
        """Traduce una tool_call del modelo en una llamada local."""

        nombre = llamada.function.name
        bruto = llamada.function.arguments or "{}"

        try:
            argumentos = json.loads(bruto)
        except json.JSONDecodeError:
            return "Error: los argumentos no son JSON válido."

        if not isinstance(argumentos, dict):
            return "Error: los argumentos deben ser un objeto JSON."

        clave = self._clave_llamada(nombre, argumentos)
        if cache is not None and clave in cache:
            print(f"\n[TOOL] Resultado reutilizado: {nombre}")
            print(f"[TOOL] Argumentos: {argumentos}\n")
            return cache[clave]

        # Mostrar qué ha decidido ejecutar el modelo
        print(f"\n[TOOL] Ejecutando: {nombre}")
        print(f"[TOOL] Argumentos: {argumentos}")

        resultado = ejecutar_herramienta(nombre, argumentos)

        print(f"[TOOL] Resultado: {resultado}\n")

        if cache is not None:
            cache[clave] = resultado

        return resultado
        
    def identificar_conocimientos(self, mensaje: str) -> list[dict]:
        """Identifica conocimientos relevantes en un mensaje del usuario."""

        # Enviamos una petición independiente al modelo.
        respuesta = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": _INSTRUCCIONES_MEMORIA
                },
                {
                    "role": "user",
                    "content": mensaje
                }
            ]
        )

        # Recuperamos el contenido devuelto por el modelo.
        contenido = respuesta.choices[0].message.content or ""

        try:
            # Convertimos el JSON de texto a un diccionario Python.
            datos = json.loads(contenido)

            conocimientos = datos.get("conocimientos", [])

            # Comprobamos que el resultado tenga la estructura esperada.
            if not isinstance(conocimientos, list):
                return []

            resultado = []

            for conocimiento in conocimientos:

                if not isinstance(conocimiento, dict):
                    continue

                categoria = conocimiento.get("categoria")
                texto = conocimiento.get("contenido")

                if (
                    isinstance(categoria, str)
                    and isinstance(texto, str)
                    and categoria.strip()
                    and texto.strip()
                ):
                    resultado.append({
                        "categoria": categoria.strip(),
                        "contenido": texto.strip()
                    })

            return resultado

        except json.JSONDecodeError:
            print("[MEMORIA] El modelo no ha devuelto un JSON válido.")
            return []

    def guardar_conocimientos(self, mensaje: str) -> None:
        """Identifica y almacena los conocimientos de un mensaje."""

        conocimientos = self.identificar_conocimientos(mensaje)

        for conocimiento in conocimientos:

            self.memory.guardar_conocimiento(
                categoria=conocimiento["categoria"],
                contenido=conocimiento["contenido"]
            )

            print(
                f"[MEMORIA] Conocimiento guardado: "
                f"{conocimiento['categoria']} - "
                f"{conocimiento['contenido']}"
            )

        # Actualizamos los conocimientos cargados en memoria.
        self.conocimientos = self.memory.cargar_conocimientos()
        # print(f"[DEBUG] Conocimientos almacenados: {self.conocimientos}")
    
    def recuperar_conocimientos(self, consulta: str) -> list[dict]:
        """Recupera conocimientos según la intención de la consulta."""

        resultado = self.identificar_intencion(consulta)

        if resultado["estado"] != "ok":
            print(f"[MEMORIA] Intención: {resultado}")
            return []

        return self.memory.buscar_conocimientos_por_categorias(
            consulta=consulta,
            categorias=resultado["categorias"],
            limite_por_categoria=1,
            umbral=0.20,
        )
   
    def identificar_intencion(self, consulta: str) -> dict:
        """Identifica las categorías de conocimiento necesarias."""
       
        instrucciones = """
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
        Respuesta: {"categorias": ["tecnologia"]}

        Pregunta: ¿Cuál es mi proyecto?
        Respuesta: {"categorias": ["proyecto"]}

        Pregunta: ¿Qué empresa proporciona mi modelo de lenguaje?
        Respuesta: {"categorias": ["proveedor"]}

        Pregunta: ¿Cómo se relacionan mi proyecto, Python y Groq?
        Respuesta: {"categorias": ["proyecto", "tecnologia", "proveedor"]}

        Pregunta: ¿Qué presupuesto necesito para construir una casa?
        Respuesta: {"categorias": []}

        Pregunta: ¿Cómo se construye una casa?
        Respuesta: {"categorias": []}

        Pregunta: ¿Qué herramientas puedo utilizar para desarrollar
        un agente de inteligencia artificial?
        Respuesta: {"categorias": []}

        Pregunta: ¿Qué herramientas estoy utilizando actualmente
        en mi agente?
        Respuesta: {"categorias": ["herramienta"]}

        Pregunta: ¿Qué quiero aprender para mejorar la memoria de mi agente?
        Respuesta: {"categorias": ["objetivo"]}

        Pregunta: ¿Qué hora es?
        Respuesta: {"categorias": []}

        FORMATO DE RESPUESTA:

        Devuelve exclusivamente un JSON válido con esta estructura:

        {"categorias": ["proyecto", "tecnologia"]}

        No utilices bloques Markdown ni delimitadores de código.
        No inventes categorías ni devuelvas explicaciones.
        """

        respuesta = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": instrucciones},
                {"role": "user", "content": consulta}
            ]
        )

        contenido = respuesta.choices[0].message.content or ""

        try:
            datos = json.loads(contenido)

            if not isinstance(datos, dict):
                return {
                    "estado": "respuesta_invalida",
                    "categorias": []
                }

            categorias = datos.get("categorias")

            if not isinstance(categorias, list):
                return {
                    "estado": "respuesta_invalida",
                    "categorias": []
                }

            categorias_validas = {
                "proyecto",
                "tecnologia",
                "proveedor",
                "herramienta",
                "preferencia",
                "objetivo"
            }

            categorias_normalizadas = []

            for categoria in categorias:
                if not isinstance(categoria, str):
                    return {
                        "estado": "respuesta_invalida",
                        "categorias": []
                    }

                categoria = categoria.strip().lower()

                if categoria not in categorias_validas:
                    return {
                        "estado": "respuesta_invalida",
                        "categorias": []
                    }

                if categoria not in categorias_normalizadas:
                    categorias_normalizadas.append(categoria)

            if not categorias_normalizadas:
                return {
                    "estado": "ninguna",
                    "categorias": []
                }

            return {
                "estado": "ok",
                "categorias": categorias_normalizadas
            }

        except json.JSONDecodeError:
            print("[MEMORIA] El modelo no ha devuelto un JSON válido.")

            return {
                "estado": "json_invalido",
                "categorias": []
            }
