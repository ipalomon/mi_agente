"""Punto de entrada: carga la clave y mantiene una conversación en consola."""

import os
import sys

from dotenv import load_dotenv

from agent import Agent


def main() -> None:
    # .env solo se lee aquí. El resto del programa usa variables ya cargadas.
    load_dotenv()
    if not os.getenv("GROQ_API_KEY"):
        print("Falta GROQ_API_KEY. Copia .env.example a .env y escribe tu clave.")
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
