"""Pruebas de Agent.ask() con cliente y memoria falsos.

No llaman a Groq ni cargan el modelo de embeddings. Cubren el flujo completo
de ask() y la degradación cuando falla alguna llamada de memoria.
"""

import copy
import json

import httpx2
import pytest
from openai import APIError

from agent import Agent


class _Message:
    def __init__(self, content: str | None = None, tool_calls: list | None = None) -> None:
        self.content = content
        self.tool_calls = tool_calls


class _Response:
    def __init__(self, message: _Message) -> None:
        self.choices = [type("Choice", (), {"message": message})()]


class FakeClient:
    """Devuelve respuestas prefijadas o lanza el error que toque en cada llamada."""

    def __init__(self, script: list) -> None:
        self._script = list(script)
        self.calls: list[dict] = []
        self.chat = self
        self.completions = self

    def create(self, **params) -> _Response:
        self.calls.append(params)
        if not self._script:
            raise AssertionError("El cliente falso se quedó sin respuestas.")
        item = self._script.pop(0)
        if isinstance(item, Exception):
            raise item
        return _Response(item)


class FakeMemory:
    """Sustituye a Memory para comprobar qué se guarda y qué se busca."""

    def __init__(self, search_results: list[dict] | None = None) -> None:
        self.saved_items: list[tuple[str, str]] = []
        self.saved_conversations: list[list[dict]] = []
        self.search_calls: list[dict] = []
        self.search_results = search_results or []

    def save_knowledge_item(self, category: str, content: str) -> None:
        self.saved_items.append((category, content))

    def save_conversation(self, messages: list[dict]) -> None:
        self.saved_conversations.append(copy.deepcopy(messages))

    def search_knowledge_by_categories(
        self,
        query: str,
        categories: list[str],
        limit_per_category: int = 1,
        threshold: float = 0.20,
    ) -> list[dict]:
        self.search_calls.append(
            {
                "query": query,
                "categories": categories,
                "limit_per_category": limit_per_category,
                "threshold": threshold,
            }
        )
        return self.search_results


def _api_error() -> APIError:
    return APIError(
        "fallo de red",
        request=httpx2.Request("POST", "https://api.groq.com/openai/v1/chat/completions"),
        body=None,
    )


def _agent(client: FakeClient, memory: FakeMemory) -> Agent:
    """Construye el agente sin cargar la memoria real ni los embeddings."""
    agent = Agent.__new__(Agent)
    agent.client = client
    agent.model = "modelo-falso"
    agent.messages = [{"role": "system", "content": "prueba"}]
    agent.memory = memory
    return agent


def test_ask_full_flow_saves_once_and_injects_memory() -> None:
    knowledge_response = json.dumps(
        {
            "knowledge_items": [
                {"category": "proyecto", "content": "Agente IA en Python"},
                {"category": "inventada", "content": "No debe guardarse"},
                {"category": " Tecnologia ", "content": "  Python 3.13  "},
                {"category": "proyecto", "content": "   "},
            ]
        }
    )
    client = FakeClient(
        [
            _Message(content=knowledge_response),
            _Message(content=json.dumps({"categories": ["proyecto"]})),
            _Message(content="Estás desarrollando un agente IA en Python."),
        ]
    )
    memory = FakeMemory(
        search_results=[
            {
                "category": "proyecto",
                "content": "Agente IA en Python",
                "similarity": 0.6,
            }
        ]
    )
    agent = _agent(client, memory)

    response = agent.ask("¿Cuál es mi proyecto?")

    assert response == "Estás desarrollando un agente IA en Python."
    assert memory.saved_items == [
        ("proyecto", "Agente IA en Python"),
        ("tecnologia", "Python 3.13"),
    ]
    assert memory.search_calls == [
        {
            "query": "¿Cuál es mi proyecto?",
            "categories": ["proyecto"],
            "limit_per_category": 1,
            "threshold": 0.20,
        }
    ]
    assert len(memory.saved_conversations) == 1
    assert memory.saved_conversations[0] == [
        {"role": "user", "content": "¿Cuál es mi proyecto?"},
        {
            "role": "assistant",
            "content": "Estás desarrollando un agente IA en Python.",
        },
    ]

    # La memoria recuperada se envía al modelo en la petición temporal...
    sent_messages = client.calls[2]["messages"]
    assert any(
        message["role"] == "system"
        and "Información relevante recuperada" in message["content"]
        and "proyecto: Agente IA en Python" in message["content"]
        for message in sent_messages
    )

    # ...pero no se queda en el historial permanente ni se guarda en disco.
    assert [message["role"] for message in agent.messages] == [
        "system",
        "user",
        "assistant",
    ]
    assert all(
        "Información relevante recuperada" not in message.get("content", "")
        for message in agent.messages
    )


def test_ask_continues_when_knowledge_api_fails(caplog) -> None:
    client = FakeClient(
        [
            _api_error(),
            _Message(content=json.dumps({"categories": ["proyecto"]})),
            _Message(content="Respuesta normal."),
        ]
    )
    memory = FakeMemory(
        search_results=[
            {
                "category": "proyecto",
                "content": "Agente IA en Python",
                "similarity": 0.5,
            }
        ]
    )
    agent = _agent(client, memory)

    with caplog.at_level("WARNING", logger="agent"):
        response = agent.ask("¿Cuál es mi proyecto?")

    assert response == "Respuesta normal."
    assert memory.saved_items == []
    assert len(memory.search_calls) == 1
    assert "No se pudo actualizar la memoria" in caplog.text
    assert len(memory.saved_conversations) == 1
    assert agent.messages[-1] == {"role": "assistant", "content": "Respuesta normal."}


def test_ask_continues_when_intent_api_fails(caplog) -> None:
    client = FakeClient(
        [
            _Message(content=json.dumps({"knowledge_items": []})),
            _api_error(),
            _Message(content="Respuesta sin memoria."),
        ]
    )
    memory = FakeMemory()
    agent = _agent(client, memory)

    with caplog.at_level("WARNING", logger="agent"):
        response = agent.ask("Hola")

    assert response == "Respuesta sin memoria."
    assert memory.saved_items == []
    assert memory.search_calls == []
    assert "No se pudo identificar la intención de memoria" in caplog.text
    assert len(memory.saved_conversations) == 1
    assert [message["role"] for message in memory.saved_conversations[0]] == [
        "user",
        "assistant",
    ]


def test_ask_saves_error_message_when_model_api_fails() -> None:
    client = FakeClient(
        [
            _Message(content=json.dumps({"knowledge_items": []})),
            _Message(content=json.dumps({"categories": []})),
            _api_error(),
        ]
    )
    memory = FakeMemory()
    agent = _agent(client, memory)

    response = agent.ask("Hola")

    assert response.startswith("No se pudo contactar con el modelo:")
    assert len(memory.saved_conversations) == 1
    assert memory.saved_conversations[0][-1]["role"] == "assistant"
    assert "No se pudo contactar con el modelo:" in memory.saved_conversations[0][-1]["content"]
    assert agent.messages[-1]["role"] == "assistant"


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ("no es json", {"status": "invalid_json", "categories": []}),
        (json.dumps({"categories": []}), {"status": "none", "categories": []}),
        (
            json.dumps({"categories": ["inventada"]}),
            {"status": "invalid_response", "categories": []},
        ),
        (
            json.dumps({"categories": [" Proyecto ", "proyecto"]}),
            {"status": "ok", "categories": ["proyecto"]},
        ),
    ],
)
def test_identify_intent(payload: str, expected: dict) -> None:
    agent = _agent(FakeClient([_Message(content=payload)]), FakeMemory())

    assert agent.identify_intent("consulta") == expected


@pytest.mark.parametrize(
    "payload",
    [
        "no es json",
        json.dumps(["una lista"]),
        json.dumps({"knowledge_items": "no es una lista"}),
    ],
)
def test_identify_knowledge_discards_invalid_payloads(payload: str) -> None:
    agent = _agent(FakeClient([_Message(content=payload)]), FakeMemory())

    assert agent.identify_knowledge("hola") == []
