
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory
from agent import Agent


memory = Memory()
agent = Agent()

"""
consultas = [
    "¿En qué estoy trabajando actualmente?",
    "¿Cuál es mi proyecto?",
    "¿Qué proyecto estoy desarrollando?",
    "¿Qué lenguaje de programación estoy utilizando?",
    "¿Qué empresa proporciona mi modelo de lenguaje?",
    "¿Qué quiero aprender para mejorar la memoria de mi agente?"
]
"""

consultas = [
    "¿Qué quiero aprender para mejorar la memoria de mi agente?",
    "¿Cómo se relacionan mi proyecto, Python y Groq?"
]

for consulta in consultas:

    print("\n" + "=" * 60)
    print(f"CONSULTA: {consulta}")
    print("=" * 60)

    # Identificamos la intención de la consulta.
    resultado = agent.identificar_intencion(consulta)

    print("Categorías identificadas:", resultado)

    if resultado["estado"] != "ok":
        print("No se recuperan conocimientos:", resultado["estado"])
        continue

    categorias = resultado["categorias"]

    for categoria in categorias:
        conocimientos = agent.memory.buscar_conocimientos_hibridos(
            consulta=consulta,
            categoria=categoria,
            limite=1,
            umbral=0.20
        )

        print(f"\nCategoría: {categoria}")
        print("Conocimientos recuperados:")

        for conocimiento in conocimientos:
            print(
                f"- {conocimiento['contenido']} "
                f"(similitud: {conocimiento['similitud']:.4f})"
            )

    resultados = memory.buscar_conocimientos_hibridos(
        consulta=consulta,
        categoria=categoria,
        limite=4
    )

    for resultado in resultados:

        print(f"\nCategoría: {resultado['categoria']}")
        print(f"Conocimiento: {resultado['contenido']}")
        print(f"Similitud: {resultado['similitud']:.4f}")
        print(f"Coincide categoría: {resultado['coincide_categoria']}")
