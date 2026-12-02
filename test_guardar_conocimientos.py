"""Pruebas de almacenamiento automático de conocimientos."""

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