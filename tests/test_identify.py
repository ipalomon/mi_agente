"""Pruebas de identificación de conocimientos."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agent import Agent


def run_tests():

    agent = Agent()

    messages = [
        "Hola, ¿qué tal?",
        "Estoy desarrollando un agente IA en Python.",
        "Utilizo Groq como proveedor LLM y Python 3.13.",
        "¿Qué hora es?",
    ]

    for message in messages:
        print("\n" + "=" * 60)
        print(f"MENSAJE: {message}")
        print("=" * 60)

        try:
            knowledge_items = agent.identify_knowledge(message)

            if knowledge_items:
                print("CONOCIMIENTOS DETECTADOS:")

                for knowledge_item in knowledge_items:
                    print(f"- Categoría: {knowledge_item['category']}")
                    print(f"  Contenido: {knowledge_item['content']}")
            else:
                print("No se han identificado conocimientos.")

        except Exception as error:
            print(f"[ERROR] {error}")


if __name__ == "__main__":
    run_tests()
