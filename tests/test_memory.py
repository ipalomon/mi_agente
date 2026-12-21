"""Pruebas del sistema de memoria persistente en un directorio temporal."""

import json
from pathlib import Path

import pytest

import memory as memory_mod
from memory import Memory


class _FakeEmbedding:
    def tolist(self) -> list[float]:
        return [1.0] + [0.0] * 383


class _FakeSentenceTransformer:
    """Evita cargar el modelo real de embeddings durante las pruebas."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def encode(self, text: str) -> _FakeEmbedding:
        return _FakeEmbedding()


@pytest.fixture
def memory(tmp_path, monkeypatch) -> Memory:
    monkeypatch.setattr(memory_mod, "SentenceTransformer", _FakeSentenceTransformer)
    return Memory(
        conversation_file=str(tmp_path / "conversation.json"),
        knowledge_file=str(tmp_path / "knowledge.json"),
    )


def test_save_and_load_conversation(memory: Memory) -> None:
    messages = [
        {"role": "user", "content": "Hola, soy Carlos."},
        {"role": "assistant", "content": "¡Hola, Carlos!"},
    ]

    memory.save_conversation(messages)

    assert memory.load_conversation() == messages
    assert Path(memory.conversation_file).exists()


def test_save_and_load_knowledge(memory: Memory) -> None:
    memory.save_knowledge_item("proyecto", "Desarrollo un agente IA en Python.")
    memory.save_knowledge_item("proveedor", "Utilizo Groq como proveedor LLM.")

    items = memory.load_knowledge()

    assert len(items) == 2
    assert items[0]["category"] == "proyecto"
    assert items[1]["category"] == "proveedor"
    assert items[0]["content"] == "Desarrollo un agente IA en Python."
    assert items[0]["date"]
    assert len(items[0]["embedding"]) == 384


def test_avoid_duplicates(memory: Memory) -> None:
    memory.save_knowledge_item("proyecto", "Desarrollo un agente IA en Python.")
    memory.save_knowledge_item("PROYECTO", "desarrollo un agente ia en python.")

    assert len(memory.load_knowledge()) == 1


def test_json_files_are_valid(memory: Memory) -> None:
    memory.save_conversation([{"role": "user", "content": "Hola."}])
    memory.save_knowledge_item("proyecto", "Desarrollo un agente IA en Python.")

    for path in (memory.conversation_file, memory.knowledge_file):
        json.loads(path.read_text(encoding="utf-8"))


def test_missing_file_returns_empty_lists(memory: Memory) -> None:
    assert memory.load_conversation() == []
    assert memory.load_knowledge() == []
    assert not Path(memory.conversation_file).exists()
    assert not Path(memory.knowledge_file).exists()


def test_corrupted_json_returns_empty_list(memory: Memory, caplog) -> None:
    Path(memory.conversation_file).write_text("{roto", encoding="utf-8")

    with caplog.at_level("WARNING", logger="memory"):
        assert memory.load_conversation() == []

    assert "JSON dañado" in caplog.text
