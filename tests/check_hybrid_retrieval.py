"""Comprueba que la recuperación híbrida solo devuelve la categoría pedida.

No carga el modelo de embeddings: la similitud sale del primer valor del
vector de cada conocimiento. Así se puede ver el umbral normal, el
respaldo y el descarte de otras categorías sin llamar a Groq.
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import memory as memory_mod
from memory import Memory


class _Similarity:
    def __init__(self, value: float) -> None:
        self._value = value

    def item(self) -> float:
        return self._value


def _cos_sim(_query, embedding) -> _Similarity:
    return _Similarity(embedding[0])


def _memory(knowledge_items: list[dict]) -> Memory:
    memory = Memory.__new__(Memory)
    memory.load_knowledge = lambda: knowledge_items
    memory.generate_embedding = lambda _query: [0.0] * 384
    return memory


def _vector(similarity: float) -> list[float]:
    return [similarity] + [0.0] * 383


def verify_only_requested_category() -> None:
    memory_mod.util.cos_sim = _cos_sim
    knowledge_items = [
        {
            "category": "proyecto",
            "content": "Desarrollo de un agente IA en Python",
            "embedding": _vector(0.90),
        },
        {
            "category": "tecnologia",
            "content": "Python",
            "embedding": _vector(0.80),
        },
        {
            "category": "objetivo",
            "content": "Aprender embeddings",
            "embedding": _vector(0.08),
        },
        {
            "category": "preferencia",
            "content": "Respuestas breves",
            "embedding": _vector(0.01),
        },
    ]
    memory = _memory(knowledge_items)

    project = memory.search_hybrid_knowledge(
        query="¿Cuál es mi proyecto?",
        category="proyecto",
        limit=4,
        threshold=0.20,
    )
    assert [item["content"] for item in project] == ["Desarrollo de un agente IA en Python"], (
        project
    )
    assert all(item["category_match"] for item in project)

    technology = memory.search_hybrid_knowledge(
        query="¿Qué lenguaje utilizo?",
        category="tecnologia",
        limit=4,
        threshold=0.20,
    )
    assert [item["content"] for item in technology] == ["Python"], technology

    goal = memory.search_hybrid_knowledge(
        query="¿Qué quiero aprender?",
        category="objetivo",
        limit=4,
        threshold=0.20,
    )
    assert [item["content"] for item in goal] == ["Aprender embeddings"], goal
    assert goal[0]["similarity"] == 0.08

    preference = memory.search_hybrid_knowledge(
        query="¿Cómo prefiero las respuestas?",
        category="preferencia",
        limit=4,
        threshold=0.20,
    )
    assert preference == [], preference

    empty = memory.search_hybrid_knowledge(
        query="   ",
        category="proyecto",
    )
    assert empty == []


if __name__ == "__main__":
    verify_only_requested_category()
    print("Recuperación híbrida: ok")
