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
    "Usa una herramienta solo cuando el dato no esté en la conversación: "
    "la hora o la fecha de hoy, un cálculo, o información actual de Internet. "
    "Cuando recibas el resultado, redáctalo para el usuario. "
    "Si la herramienta devuelve un error, explícalo y no inventes el dato. "
    "Si no hace falta ninguna herramienta, responde directamente."
)

_INSTRUCCIONES_MEMORIA = """
Analiza el mensaje del usuario e identifica información que pueda ser
útil para recordar en futuras conversaciones.

Considera relevante:
- Proyectos que está desarrollando. Categoría: proyecto.
- Lenguajes de programación y versiones. Categoría: tecnologia.
- Herramientas, frameworks y librerías. Categoría: herramienta.
- Proveedores de servicios LLM. Categoría: proveedor.
- Preferencias estables de trabajo o configuración. Categoría: preferencia.
- Objetivos y decisiones importantes de sus proyectos. Categoría: objetivo.

Utiliza siempre la categoría más específica posible.
No utilices la categoría proyecto para información que tenga
una categoría más específica.

No consideres relevante:
- Saludos y conversaciones triviales.
- Preguntas puntuales.
- Información temporal que pronto dejará de ser útil.
- Contraseñas, claves API, credenciales o información sensible.

Devuelve exclusivamente un JSON válido con esta estructura:

{
    "conocimientos": [
        {
            "categoria": "proyecto",
            "contenido": "Descripción del conocimiento"
        }
    ]
}

Si no encuentras información relevante, devuelve:

{
    "conocimientos": []
}

No inventes información ni añadas datos que el usuario no haya proporcionado.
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
        # Recuperamos los mensajes de conversaciones anteriores.
        # Recuperamos el historial de conversaciones.
        self.mensajes.extend(self.memory.cargar_conversacion())
        self.conocimientos = self.memory.cargar_conocimientos()

    def preguntar(self, texto: str) -> str:
        """Añade la pregunta del usuario y recorre el bucle hasta una respuesta."""
        self.mensajes.append({"role": "user", "content": texto})
         # Guardamos el historial sin las instrucciones del sistema.
        self.memory.guardar(self.mensajes[1:])
        try:            
            return self._bucle()
        except APIError as exc:
            # La pregunta ya está en el historial; se anota el fallo para
            # que un turno posterior no crea que el modelo contestó.
            aviso = f"No se pudo contactar con el modelo: {exc}"
            self.mensajes.append({"role": "assistant", "content": aviso})
            #  persistimos también el mensaje de error.
            self.memory.guardar(self.mensajes[1:])
            return aviso

    def _bucle(self) -> str:
        """Una iteración = una llamada al modelo, más las herramientas que pida."""
        for _ in range(MAX_ITERACIONES):
            respuesta = self.client.chat.completions.create(
                model=self.model,
                messages=self.mensajes,
                tools=OPENAI_TOOLS,
                tool_choice="auto",
            )
            mensaje = respuesta.choices[0].message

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
                        "content": self._ejecutar(llamada),
                    }
                )

        aviso = "Se alcanzó el límite de herramientas sin una respuesta final."
        self.mensajes.append({"role": "assistant", "content": aviso})

        #  guardamos el historial aunque se alcance el límite.
        # self.memory.guardar(self.mensajes[1:])
        self.memory.guardar_conversacion(self.mensajes[1:])
        return aviso

    def _ejecutar(self, llamada) -> str:
        """Traduce una tool_call del modelo en una llamada local."""

        nombre = llamada.function.name
        bruto = llamada.function.arguments or "{}"

        try:
            argumentos = json.loads(bruto)
        except json.JSONDecodeError:
            return "Error: los argumentos no son JSON válido."

        if not isinstance(argumentos, dict):
            return "Error: los argumentos deben ser un objeto JSON."

        # Mostrar qué ha decidido ejecutar el modelo
        print(f"\n[TOOL] Ejecutando: {nombre}")
        print(f"[TOOL] Argumentos: {argumentos}")

        resultado = ejecutar_herramienta(nombre, argumentos)

        print(f"[TOOL] Resultado: {resultado}\n")

        return 
        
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