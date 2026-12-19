"""Herramientas que el agente puede pedir, pero que ejecuta Python.

Este módulo no habla con OpenAI. Solo define:
- funciones que devuelven texto (éxito o error);
- el esquema JSON que el modelo usa para decidir si llamarlas;
- un despacho por nombre, que es lo único que conoce el agente.
"""

import ast
import operator
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from ddgs import DDGS
from ddgs.exceptions import DDGSException


def fecha_hora(zona: str | None = None) -> str:
    """Devuelve la fecha y hora actuales en ISO 8601.

    Sin `zona` se usa la hora local del equipo. Con `zona` se espera un
    nombre IANA, por ejemplo Europe/Madrid.
    """
    try:
        if zona:
            ahora = datetime.now(ZoneInfo(zona))
        else:
            ahora = datetime.now().astimezone()
    except ZoneInfoNotFoundError:
        return f"Error: zona horaria desconocida: {zona}"
    except Exception as exc:
        return f"Error: no se pudo obtener la fecha ({exc})."
    return ahora.isoformat(timespec="seconds")


# Solo estas operaciones pasan el filtro. Cualquier nombre, llamada o
# atributo (por ejemplo __import__) queda fuera del árbol permitido.
_OPERADORES = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARIOS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _evaluar_nodo(nodo: ast.AST) -> int | float:
    """Recorre el árbol de la expresión y calcula solo nodos seguros."""
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, (int, float)):
        # bool es subclase de int; rechazarlo evita aceptar True/False.
        if isinstance(nodo.value, bool):
            raise ValueError("valor no numérico")
        return nodo.value

    if isinstance(nodo, ast.UnaryOp) and type(nodo.op) in _UNARIOS:
        return _UNARIOS[type(nodo.op)](_evaluar_nodo(nodo.operand))

    if isinstance(nodo, ast.BinOp) and type(nodo.op) in _OPERADORES:
        izquierda = _evaluar_nodo(nodo.left)
        derecha = _evaluar_nodo(nodo.right)
        # Una potencia enorme puede bloquear el proceso; se corta antes.
        if isinstance(nodo.op, ast.Pow) and (
            abs(derecha) > 10 or abs(izquierda) > 1_000_000
        ):
            raise ValueError("potencia demasiado grande")
        return _OPERADORES[type(nodo.op)](izquierda, derecha)

    raise ValueError("expresión no permitida")


def calcular(expresion: str) -> str:
    """Evalúa una expresión aritmética sin usar eval().

    Acepta números, paréntesis y + - * / // % **. El resto se rechaza
    y se devuelve como texto de error para que el modelo lo explique.
    """
    if not isinstance(expresion, str) or not expresion.strip():
        return "Error: la expresión está vacía."
    if len(expresion) > 200:
        return "Error: la expresión es demasiado larga."

    try:
        arbol = ast.parse(expresion, mode="eval")
        resultado = _evaluar_nodo(arbol.body)
    except ZeroDivisionError:
        return "Error: división por cero."
    except (SyntaxError, ValueError, TypeError, OverflowError) as exc:
        return f"Error: no se pudo calcular la expresión ({exc})."

    if isinstance(resultado, float) and resultado.is_integer():
        resultado = int(resultado)
    return str(resultado)


def buscar_web(consulta: str, max_resultados: int = 3) -> str:
    """Busca en DuckDuckGo y devuelve título, URL y extracto.

    No hace falta una segunda API key. Si falla la red o no hay
    resultados, el texto de error vuelve al modelo.
    """
    consulta = consulta.strip() if isinstance(consulta, str) else ""
    if not consulta:
        return "Error: la consulta está vacía."

    try:
        limite = int(max_resultados)
    except (TypeError, ValueError):
        limite = 3
    limite = max(1, min(5, limite))

    try:
        # Import local: el resto de herramientas funciona aunque falte ddgs.
        from ddgs import DDGS
        from ddgs.exceptions import DDGSException

        resultados = DDGS().text(consulta, max_results=limite)
    except DDGSException as exc:
        # La librería no devuelve lista vacía: lanza esta excepción.
        if "No results found" in str(exc):
            return "No se encontraron resultados."
        return f"Error: no se pudo buscar en Internet ({exc})."
    except Exception as exc:
        return f"Error: no se pudo buscar en Internet ({exc})."

    if not resultados:
        return "No se encontraron resultados."

    lineas = []
    for indice, item in enumerate(resultados, start=1):
        titulo = item.get("title") or "(sin título)"
        url = item.get("href") or item.get("url") or ""
        extracto = item.get("body") or ""
        lineas.append(f"{indice}. {titulo}\n   {url}\n   {extracto}")
    return "\n".join(lineas)


# El agente solo conoce este mapa. Añadir una herramienta es registrar
# la función aquí y describirla en OPENAI_TOOLS.
HERRAMIENTAS = {
    "fecha_hora": fecha_hora,
    "calcular": calcular,
    "buscar_web": buscar_web,
}


def ejecutar_herramienta(nombre: str, argumentos: dict) -> str:
    """Llama a una herramienta por nombre. Nunca propaga la excepción."""
    funcion = HERRAMIENTAS.get(nombre)
    if funcion is None:
        return f"Error: herramienta desconocida: {nombre}"
    try:
        return str(funcion(**argumentos))
    except TypeError as exc:
        return f"Error: argumentos inválidos para {nombre} ({exc})."
    except Exception as exc:
        return f"Error: la herramienta {nombre} falló ({exc})."


# Esquema que ve el modelo. La descripción es lo que le hace elegir
# una herramienta u otra; el código no contiene reglas del tipo
# "si el usuario dice hora, llama a fecha_hora".
OPENAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "fecha_hora",
            "description": (
                "Devuelve la fecha y hora actuales. Úsala cuando el usuario "
                "pregunte la hora, la fecha o el día de hoy. No la uses para "
                "fechas históricas."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "zona": {
                        "type": "string",
                        "description": (
                            "Zona IANA opcional, por ejemplo Europe/Madrid. "
                            "Si se omite, se usa la zona local del equipo."
                        ),
                    }
                },
                "required": [],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calcular",
            "description": (
                "Calcula una expresión aritmética. Úsala para cuentas, "
                "porcentajes y potencias. No la uses para razonar en lenguaje natural."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expresion": {
                        "type": "string",
                        "description": "Expresión con números y + - * / // % ** y paréntesis.",
                    }
                },
                "required": ["expresion"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_web",
            "description": (
                "Busca información reciente o factual en Internet y devuelve "
                "títulos, enlaces y fragmentos. No abre las páginas. Úsala "
                "cuando la respuesta dependa de datos que pueden haber cambiado "
                "o que no conoces con seguridad. No la repitas con una consulta "
                "equivalente si ya devolvió resultados útiles: responde con esos "
                "fragmentos."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {
                        "type": "string",
                        "description": "Texto de búsqueda, en el idioma de la pregunta.",
                    },
                    "max_resultados": {
                        "type": "integer",
                        "description": "Número de resultados, entre 1 y 5. Por defecto 3.",
                    },
                },
                "required": ["consulta"],
                "additionalProperties": False,
            },
        },
    },
]
