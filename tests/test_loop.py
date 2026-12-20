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

import agent as agent_mod
from agent import MAX_ITERATIONS, Agent


class _Function:
    def __init__(self, name: str, arguments: str) -> None:
        self.name = name
        self.arguments = arguments


class _ToolCall:
    def __init__(self, identifier: str, name: str, arguments: dict) -> None:
        self.id = identifier
        self.function = _Function(name, json.dumps(arguments))


class _Message:
    def __init__(self, content: str | None = None, tool_calls: list | None = None) -> None:
        self.content = content
        self.tool_calls = tool_calls

    def model_dump(self, exclude_none: bool = False) -> dict:
        data = {
            "role": "assistant",
            "content": self.content,
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in (self.tool_calls or [])
            ],
        }
        if exclude_none:
            return {key: value for key, value in data.items() if value is not None}
        return data


class _Response:
    def __init__(self, message: _Message) -> None:
        self.choices = [type("Eleccion", (), {"message": message})()]


class FakeClient:
    def __init__(self, script: list[_Message]) -> None:
        self._script = list(script)
        self.calls: list[dict] = []
        self.chat = self
        self.completions = self

    def create(self, **params) -> _Response:
        self.calls.append(params)
        if not self._script:
            raise AssertionError("El cliente falso se quedó sin respuestas.")
        return _Response(self._script.pop(0))


def _agent(client: FakeClient) -> Agent:
    """Construye el agente sin cargar la memoria ni los embeddings."""
    agent = Agent.__new__(Agent)
    agent.client = client
    agent.model = "modelo-falso"
    agent.messages = [{"role": "system", "content": "prueba"}]
    return agent


def _fake_executor(counter: dict):
    def run(name: str, arguments: dict) -> str:
        counter["n"] += 1
        counter["calls"].append((name, arguments))
        if name == "calculate":
            return "4"
        if name == "search_web":
            return "1. Resultado\n   https://ejemplo.test\n   fragmento"
        return "ok"

    return run


def check_no_tool() -> None:
    client = FakeClient([_Message(content="Un triángulo tiene tres lados.")])
    agent = _agent(client)

    text = agent._loop()

    assert text == "Un triángulo tiene tres lados.", text
    assert len(client.calls) == 1
    assert "tools" in client.calls[0]
    assert agent.messages[-1]["role"] == "assistant"
    assert agent.messages[-1]["content"] == text


def check_single_tool() -> None:
    client = FakeClient(
        [
            _Message(tool_calls=[_ToolCall("c1", "calculate", {"expression": "2+2"})]),
            _Message(content="El resultado es 4."),
        ]
    )
    counter = {"n": 0, "calls": []}
    agent_mod.execute_tool = _fake_executor(counter)
    agent = _agent(client)

    text = agent._loop()

    assert text == "El resultado es 4.", text
    assert counter["n"] == 1
    assert counter["calls"][0][0] == "calculate"
    roles = [message["role"] for message in agent.messages]
    assert roles == ["system", "assistant", "tool", "assistant"], roles
    assert "tool_calls" in agent.messages[1]
    assert agent.messages[2]["tool_call_id"] == "c1"
    assert agent.messages[2]["content"] == "4"


def check_several_and_cache() -> None:
    client = FakeClient(
        [
            _Message(
                tool_calls=[
                    _ToolCall("b1", "search_web", {"query": "Precio del café"}),
                    _ToolCall("c1", "calculate", {"expression": "15*2"}),
                ]
            ),
            _Message(
                tool_calls=[
                    _ToolCall("b2", "search_web", {"query": "  precio   del café "}),
                ]
            ),
            _Message(content="El doble de 15 es 30. El fragmento ya estaba."),
        ]
    )
    counter = {"n": 0, "calls": []}
    agent_mod.execute_tool = _fake_executor(counter)
    agent = _agent(client)

    text = agent._loop()

    assert text.startswith("El doble de 15"), text
    assert counter["n"] == 2, counter
    names = [name for name, _ in counter["calls"]]
    assert names == ["search_web", "calculate"], names
    tool_contents = [
        message["content"] for message in agent.messages if message["role"] == "tool"
    ]
    assert tool_contents[0] == tool_contents[2]
    assert "tools" in client.calls[0]
    assert "tools" in client.calls[1]


def check_limit_without_tools() -> None:
    script = [
        _Message(tool_calls=[_ToolCall(f"b{i}", "search_web", {"query": f"consulta {i}"})])
        for i in range(MAX_ITERATIONS - 1)
    ]
    script.append(_Message(content="Respondo con lo que ya tengo."))
    client = FakeClient(script)
    counter = {"n": 0, "calls": []}
    agent_mod.execute_tool = _fake_executor(counter)
    agent = _agent(client)

    text = agent._loop()

    assert text == "Respondo con lo que ya tengo.", text
    assert len(client.calls) == MAX_ITERATIONS
    assert "tools" not in client.calls[-1]
    assert all("tools" in tool_call for tool_call in client.calls[:-1])
    assert counter["n"] == MAX_ITERATIONS - 1


def main() -> None:
    check_no_tool()
    check_single_tool()
    check_several_and_cache()
    check_limit_without_tools()
    print("Bucle: ok")


if __name__ == "__main__":
    main()
