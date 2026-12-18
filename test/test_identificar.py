
"""Pruebas de identificación de conocimientos."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from agent import Agent


def ejecutar_pruebas():

    agente = Agent()

    mensajes = [
        "Hola, ¿qué tal?",
        "Estoy desarrollando un agente IA en Python.",
        "Utilizo Groq como proveedor LLM y Python 3.13.",
        "¿Qué hora es?"
    ]

    for mensaje in mensajes:

        print("\n" + "=" * 60)
        print(f"MENSAJE: {mensaje}")
        print("=" * 60)

        try:
            conocimientos = agente.identificar_conocimientos(mensaje)

            if conocimientos:
                print("CONOCIMIENTOS DETECTADOS:")

                for conocimiento in conocimientos:
                    print(
                        f"- Categoría: {conocimiento['categoria']}"
                    )
                    print(
                        f"  Contenido: {conocimiento['contenido']}"
                    )
            else:
                print("No se han identificado conocimientos.")

        except Exception as error:
            print(f"[ERROR] {error}")


if __name__ == "__main__":
    ejecutar_pruebas()
