"""Pruebas del bucle de herramientas con un cliente falso.

No llama a Groq ni carga el modelo de embeddings. Comprueba tres caminos:
ninguna herramienta, una herramienta, varias herramientas con repetición,
y la última iteración forzada sin herramientas.
"""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import agent as agente_mod
from agent import MAX_ITERACIONES, Agent


class _Funcion:
    def __init__(self, name: str, arguments: str) -> None:
        self.name = name
        self.arguments = arguments


class _Llamada:
    def __init__(self, identificador: str, nombre: str, argumentos: dict) -> None:
        self.id = identificador
        self.function = _Funcion(nombre, json.dumps(argumentos))


class _Mensaje:
    def __init__(self, content: str | None = None, tool_calls: list | None = None) -> None:
        self.content = content
        self.tool_calls = tool_calls

    def model_dump(self, exclude_none: bool = False) -> dict:
        datos = {
            "role": "assistant",
            "content": self.content,
            "tool_calls": [
                {
                    "id": llamada.id,
                    "type": "function",
                    "function": {
                        "name": llamada.function.name,
                        "arguments": llamada.function.arguments,
                    },
                }
                for llamada in (self.tool_calls or [])
            ],
        }
        if exclude_none:
            return {clave: valor for clave, valor in datos.items() if valor is not None}
        return datos


class _Respuesta:
    def __init__(self, mensaje: _Mensaje) -> None:
        self.choices = [type("Eleccion", (), {"message": mensaje})()]


class ClienteFalso:
    def __init__(self, guion: list[_Mensaje]) -> None:
        self._guion = list(guion)
        self.llamadas: list[dict] = []
        self.chat = self
        self.completions = self

    def create(self, **parametros) -> _Respuesta:
        self.llamadas.append(parametros)
        if not self._guion:
            raise AssertionError("El cliente falso se quedó sin respuestas.")
        return _Respuesta(self._guion.pop(0))


def _agente(cliente: ClienteFalso) -> Agent:
    """Construye el agente sin cargar la memoria ni los embeddings."""
    agente = Agent.__new__(Agent)
    agente.client = cliente
    agente.model = "modelo-falso"
    agente.mensajes = [{"role": "system", "content": "prueba"}]
    return agente


def _ejecuciones(contador: dict):
    def ejecutar(nombre: str, argumentos: dict) -> str:
        contador["n"] += 1
        contador["llamadas"].append((nombre, argumentos))
        if nombre == "calcular":
            return "4"
        if nombre == "buscar_web":
            return "1. Resultado\n   https://ejemplo.test\n   fragmento"
        return "ok"

    return ejecutar


def prueba_sin_herramienta() -> None:
    cliente = ClienteFalso([_Mensaje(content="Un triángulo tiene tres lados.")])
    agente = _agente(cliente)

    texto = agente._bucle()

    assert texto == "Un triángulo tiene tres lados.", texto
    assert len(cliente.llamadas) == 1
    assert "tools" in cliente.llamadas[0]
    assert agente.mensajes[-1]["role"] == "assistant"
    assert agente.mensajes[-1]["content"] == texto


def prueba_una_herramienta() -> None:
    cliente = ClienteFalso(
        [
            _Mensaje(tool_calls=[_Llamada("c1", "calcular", {"expresion": "2+2"})]),
            _Mensaje(content="El resultado es 4."),
        ]
    )
    contador = {"n": 0, "llamadas": []}
    agente_mod.ejecutar_herramienta = _ejecuciones(contador)
    agente = _agente(cliente)

    texto = agente._bucle()

    assert texto == "El resultado es 4.", texto
    assert contador["n"] == 1
    assert contador["llamadas"][0][0] == "calcular"
    roles = [mensaje["role"] for mensaje in agente.mensajes]
    assert roles == ["system", "assistant", "tool", "assistant"], roles
    assert "tool_calls" in agente.mensajes[1]
    assert agente.mensajes[2]["tool_call_id"] == "c1"
    assert agente.mensajes[2]["content"] == "4"


def prueba_varias_y_cache() -> None:
    cliente = ClienteFalso(
        [
            _Mensaje(
                tool_calls=[
                    _Llamada("b1", "buscar_web", {"consulta": "Precio del café"}),
                    _Llamada("c1", "calcular", {"expresion": "15*2"}),
                ]
            ),
            _Mensaje(
                tool_calls=[
                    _Llamada("b2", "buscar_web", {"consulta": "  precio   del café "}),
                ]
            ),
            _Mensaje(content="El doble de 15 es 30. El fragmento ya estaba."),
        ]
    )
    contador = {"n": 0, "llamadas": []}
    agente_mod.ejecutar_herramienta = _ejecuciones(contador)
    agente = _agente(cliente)

    texto = agente._bucle()

    assert texto.startswith("El doble de 15"), texto
    assert contador["n"] == 2, contador
    nombres = [nombre for nombre, _ in contador["llamadas"]]
    assert nombres == ["buscar_web", "calcular"], nombres
    contenidos_tool = [
        mensaje["content"] for mensaje in agente.mensajes if mensaje["role"] == "tool"
    ]
    assert contenidos_tool[0] == contenidos_tool[2]
    assert "tools" in cliente.llamadas[0]
    assert "tools" in cliente.llamadas[1]


def prueba_limite_sin_tools() -> None:
    guion = [
        _Mensaje(tool_calls=[_Llamada(f"b{i}", "buscar_web", {"consulta": f"consulta {i}"})])
        for i in range(MAX_ITERACIONES - 1)
    ]
    guion.append(_Mensaje(content="Respondo con lo que ya tengo."))
    cliente = ClienteFalso(guion)
    contador = {"n": 0, "llamadas": []}
    agente_mod.ejecutar_herramienta = _ejecuciones(contador)
    agente = _agente(cliente)

    texto = agente._bucle()

    assert texto == "Respondo con lo que ya tengo.", texto
    assert len(cliente.llamadas) == MAX_ITERACIONES
    assert "tools" not in cliente.llamadas[-1]
    assert all("tools" in llamada for llamada in cliente.llamadas[:-1])
    assert contador["n"] == MAX_ITERACIONES - 1


def main() -> None:
    prueba_sin_herramienta()
    prueba_una_herramienta()
    prueba_varias_y_cache()
    prueba_limite_sin_tools()
    print("Bucle: ok")


if __name__ == "__main__":
    main()
