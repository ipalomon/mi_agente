
"""Pruebas de recuperación de conocimientos."""

from agent import Agent


def ejecutar_pruebas():

    agente = Agent()

    consultas = [
        "¿Qué proyecto estoy desarrollando?",
        "¿Qué lenguaje de programación utilizo?",
        "¿Qué proveedor LLM utilizo?"
    ]

    for consulta in consultas:

        print(f"\nCONSULTA: {consulta}")

        resultados = agente.recuperar_conocimientos(consulta)

        if resultados:
            for conocimiento in resultados:
                print(
                    f"- {conocimiento['categoria']}: "
                    f"{conocimiento['contenido']}"
                )
        else:
            print("No se encontraron conocimientos.")


if __name__ == "__main__":
    ejecutar_pruebas()
