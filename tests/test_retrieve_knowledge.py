"""Pruebas de recuperación de conocimientos."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agent import Agent


def run_tests():

    agent = Agent()

    queries = [
        "¿Qué proyecto estoy desarrollando?",
        "¿Qué lenguaje de programación utilizo?",
        "¿Qué proveedor LLM utilizo?",
    ]

    for query in queries:
        print(f"\nCONSULTA: {query}")

        results = agent.retrieve_knowledge(query)

        if results:
            for knowledge_item in results:
                print(f"- {knowledge_item['category']}: {knowledge_item['content']}")
        else:
            print("No se encontraron conocimientos.")


if __name__ == "__main__":
    run_tests()
