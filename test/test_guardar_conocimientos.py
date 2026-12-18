"""Pruebas de almacenamiento automático de conocimientos."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agent import Agent


def ejecutar_prueba():

    agente = Agent()

    mensaje = (
        "Estoy desarrollando un agente IA en Python "
        "y utilizo Groq como proveedor LLM."
    )

    print(f"\nMENSAJE: {mensaje}")

    agente.guardar_conocimientos(mensaje)

    print("\nCONOCIMIENTOS ALMACENADOS:")

    for conocimiento in agente.conocimientos:
        print(
            f"- {conocimiento['categoria']}: "
            f"{conocimiento['contenido']}"
        )


if __name__ == "__main__":
    ejecutar_prueba()