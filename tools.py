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

from skills import load_skill_content


def get_datetime(timezone: str | None = None) -> str:
    """Devuelve la fecha y hora actuales en ISO 8601.

    Sin `zona` se usa la hora local del equipo. Con `zona` se espera un
    nombre IANA, por ejemplo Europe/Madrid.
    """
    try:
        if timezone:
            now = datetime.now(ZoneInfo(timezone))
        else:
            now = datetime.now().astimezone()
    except ZoneInfoNotFoundError:
        return f"Error: zona horaria desconocida: {timezone}"
    except Exception as exc:
        return f"Error: no se pudo obtener la fecha ({exc})."
    return now.isoformat(timespec="seconds")


# Solo estas operaciones pasan el filtro. Cualquier nombre, llamada o
# atributo (por ejemplo __import__) queda fuera del árbol permitido.
_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _evaluate_node(node: ast.AST) -> int | float:
    """Recorre el árbol de la expresión y calcula solo nodos seguros."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        # bool es subclase de int; rechazarlo evita aceptar True/False.
        if isinstance(node.value, bool):
            raise ValueError("valor no numérico")
        return node.value

    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPERATORS:
        return _UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand))

    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)
        # Una potencia enorme puede bloquear el proceso; se corta antes.
        if isinstance(node.op, ast.Pow) and (
            abs(right) > 10 or abs(left) > 1_000_000
        ):
            raise ValueError("potencia demasiado grande")
        return _OPERATORS[type(node.op)](left, right)

    raise ValueError("expresión no permitida")


def calculate(expression: str) -> str:
    """Evalúa una expresión aritmética sin usar eval().

    Acepta números, paréntesis y + - * / // % **. El resto se rechaza
    y se devuelve como texto de error para que el modelo lo explique.
    """
    if not isinstance(expression, str) or not expression.strip():
        return "Error: la expresión está vacía."
    if len(expression) > 200:
        return "Error: la expresión es demasiado larga."

    try:
        tree = ast.parse(expression, mode="eval")
        result = _evaluate_node(tree.body)
    except ZeroDivisionError:
        return "Error: división por cero."
    except (SyntaxError, ValueError, TypeError, OverflowError) as exc:
        return f"Error: no se pudo calcular la expresión ({exc})."

    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return str(result)


def search_web(query: str, max_results: int = 3) -> str:
    """Busca en DuckDuckGo y devuelve título, URL y extracto.

    No hace falta una segunda API key. Si falla la red o no hay
    resultados, el texto de error vuelve al modelo.
    """
    query = query.strip() if isinstance(query, str) else ""
    if not query:
        return "Error: la consulta está vacía."

    try:
        limit = int(max_results)
    except (TypeError, ValueError):
        limit = 3
    limit = max(1, min(5, limit))

    try:
        # Import local: el resto de herramientas funciona aunque falte ddgs.
        from ddgs import DDGS
        from ddgs.exceptions import DDGSException

        results = DDGS().text(query, max_results=limit)
    except DDGSException as exc:
        # La librería no devuelve lista vacía: lanza esta excepción.
        if "No results found" in str(exc):
            return "No se encontraron resultados."
        return f"Error: no se pudo buscar en Internet ({exc})."
    except Exception as exc:
        return f"Error: no se pudo buscar en Internet ({exc})."

    if not results:
        return "No se encontraron resultados."

    lines = []
    for index, item in enumerate(results, start=1):
        title = item.get("title") or "(sin título)"
        url = item.get("href") or item.get("url") or ""
        excerpt = item.get("body") or ""
        lines.append(f"{index}. {title}\n   {url}\n   {excerpt}")
    return "\n".join(lines)


def load_skill(name: str) -> str:
    """Devuelve las instrucciones completas de una habilidad (SKILL.md)."""
    return load_skill_content(name)


# El agente solo conoce este mapa. Añadir una herramienta es registrar
# la función aquí y describirla en OPENAI_TOOLS.
TOOLS = {
    "get_datetime": get_datetime,
    "calculate": calculate,
    "search_web": search_web,
    "load_skill": load_skill,
}


def execute_tool(name: str, arguments: dict) -> str:
    """Llama a una herramienta por nombre. Nunca propaga la excepción."""
    function = TOOLS.get(name)
    if function is None:
        return f"Error: herramienta desconocida: {name}"
    try:
        return str(function(**arguments))
    except TypeError as exc:
        return f"Error: argumentos inválidos para {name} ({exc})."
    except Exception as exc:
        return f"Error: la herramienta {name} falló ({exc})."


# Esquema que ve el modelo. La descripción es lo que le hace elegir
# una herramienta u otra; el código no contiene reglas del tipo
# "si el usuario dice hora, llama a get_datetime".
OPENAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_datetime",
            "description": (
                "Devuelve la fecha y hora actuales. Úsala cuando el usuario "
                "pregunte la hora, la fecha o el día de hoy. No la uses para "
                "fechas históricas."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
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
            "name": "calculate",
            "description": (
                "Calcula una expresión aritmética. Úsala para cuentas, "
                "porcentajes y potencias. No la uses para razonar en lenguaje natural."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "Expresión con números y + - * / // % ** y paréntesis.",
                    }
                },
                "required": ["expression"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_web",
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
                    "query": {
                        "type": "string",
                        "description": "Texto de búsqueda, en el idioma de la pregunta.",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Número de resultados, entre 1 y 5. Por defecto 3.",
                    },
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "load_skill",
            "description": (
                "Carga las instrucciones completas de una habilidad (SKILL.md) "
                "del catálogo del sistema. Úsala cuando la petición del usuario "
                "encaje con la descripción de una habilidad, antes de responder."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Nombre exacto de la habilidad del catálogo.",
                    }
                },
                "required": ["name"],
                "additionalProperties": False,
            },
        },
    },
]
