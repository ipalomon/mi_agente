"""Pruebas de la construcción del cliente según el proveedor configurado."""

import agent as agent_mod
from agent import Agent


class _DummyClient:
    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs


class _DummyMemory:
    def __init__(self, *args, **kwargs) -> None:
        pass


def _patch_env(monkeypatch, base_url: str) -> None:
    monkeypatch.setattr(agent_mod, "OpenAI", _DummyClient)
    monkeypatch.setattr(agent_mod, "Memory", _DummyMemory)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setenv("GROQ_BASE_URL", base_url)
    monkeypatch.setenv("GROQ_MODEL", "modelo-de-prueba")
    monkeypatch.delenv("OPENCODE_SESSION_ID", raising=False)


def test_opencode_anade_una_sesion_distinta_por_agente(monkeypatch) -> None:
    _patch_env(monkeypatch, "https://opencode.ai/zen/go/v1")

    first = Agent()
    second = Agent()

    first_session = first.client.kwargs["default_headers"]["x-opencode-session"]
    second_session = second.client.kwargs["default_headers"]["x-opencode-session"]
    assert first_session
    assert second_session
    assert first_session != second_session


def test_opencode_respeta_la_sesion_configurada(monkeypatch) -> None:
    _patch_env(monkeypatch, "https://opencode.ai/zen/go/v1")
    monkeypatch.setenv("OPENCODE_SESSION_ID", "sesion-fija")

    agent = Agent()

    assert agent.client.kwargs["default_headers"]["x-opencode-session"] == "sesion-fija"


def test_groq_no_anade_cabecera_de_opencode(monkeypatch) -> None:
    _patch_env(monkeypatch, "https://api.groq.com/openai/v1")

    agent = Agent()

    assert "x-opencode-session" not in agent.client.kwargs["default_headers"]
