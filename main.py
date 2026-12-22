"""Punto de entrada: carga la clave y mantiene una conversación en consola."""

import logging
import os
import sys

from dotenv import load_dotenv

from agent import Agent


def main() -> None:
    # Cargamos .env antes de crear el agente.
    load_dotenv()
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
        format="%(levelname)s %(name)s: %(message)s",
    )
    if not os.getenv("LLM_API_KEY"):
        print("Falta LLM_API_KEY. Copia .env.example a .env y escribe tu clave.")
        sys.exit(1)
    if not os.getenv("LLM_MODEL"):
        print("Falta LLM_MODEL. Copia .env.example a .env y escribe el modelo.")
        sys.exit(1)

    agent = Agent()
    print("Agente listo. Escribe 'salir' para terminar.")

    while True:
        try:
            text = input("Tú: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not text:
            continue
        if text.lower() in {"salir", "exit", "quit"}:
            break

        print("Agente:", agent.ask(text))


if __name__ == "__main__":
    main()
