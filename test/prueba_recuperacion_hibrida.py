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

import memory as memoria_mod
from memory import Memory


class _Similitud:
    def __init__(self, valor: float) -> None:
        self._valor = valor

    def item(self) -> float:
        return self._valor


def _cos_sim(_consulta, embedding) -> _Similitud:
    return _Similitud(embedding[0])


def _memoria(conocimientos: list[dict]) -> Memory:
    memoria = Memory.__new__(Memory)
    memoria.cargar_conocimientos = lambda: conocimientos
    memoria.generar_embedding = lambda _consulta: [0.0] * 384
    return memoria


def _vector(similitud: float) -> list[float]:
    return [similitud] + [0.0] * 383


def verificar_solo_categoria_solicitada() -> None:
    memoria_mod.util.cos_sim = _cos_sim
    conocimientos = [
        {
            "categoria": "proyecto",
            "contenido": "Desarrollo de un agente IA en Python",
            "embedding": _vector(0.90),
        },
        {
            "categoria": "tecnologia",
            "contenido": "Python",
            "embedding": _vector(0.80),
        },
        {
            "categoria": "objetivo",
            "contenido": "Aprender embeddings",
            "embedding": _vector(0.08),
        },
        {
            "categoria": "preferencia",
            "contenido": "Respuestas breves",
            "embedding": _vector(0.01),
        },
    ]
    memoria = _memoria(conocimientos)

    proyecto = memoria.buscar_conocimientos_hibridos(
        consulta="¿Cuál es mi proyecto?",
        categoria="proyecto",
        limite=4,
        umbral=0.20,
    )
    assert [item["contenido"] for item in proyecto] == ["Desarrollo de un agente IA en Python"], (
        proyecto
    )
    assert all(item["coincide_categoria"] for item in proyecto)

    tecnologia = memoria.buscar_conocimientos_hibridos(
        consulta="¿Qué lenguaje utilizo?",
        categoria="tecnologia",
        limite=4,
        umbral=0.20,
    )
    assert [item["contenido"] for item in tecnologia] == ["Python"], tecnologia

    objetivo = memoria.buscar_conocimientos_hibridos(
        consulta="¿Qué quiero aprender?",
        categoria="objetivo",
        limite=4,
        umbral=0.20,
    )
    assert [item["contenido"] for item in objetivo] == ["Aprender embeddings"], objetivo
    assert objetivo[0]["similitud"] == 0.08

    preferencia = memoria.buscar_conocimientos_hibridos(
        consulta="¿Cómo prefiero las respuestas?",
        categoria="preferencia",
        limite=4,
        umbral=0.20,
    )
    assert preferencia == [], preferencia

    vacia = memoria.buscar_conocimientos_hibridos(
        consulta="   ",
        categoria="proyecto",
    )
    assert vacia == []


if __name__ == "__main__":
    verificar_solo_categoria_solicitada()
    print("Recuperación híbrida: ok")
