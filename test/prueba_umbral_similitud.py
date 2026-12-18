
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory
from agent import Agent


memory = Memory()
agent = Agent()

consultas = [
    "¿En qué estoy trabajando actualmente?",
    "¿Cuál es mi proyecto?",
    "¿Qué lenguaje de programación estoy utilizando?",
    "¿Qué empresa proporciona mi modelo de lenguaje?",
    "¿Qué quiero aprender para mejorar la memoria de mi agente?"
]

umbrales = [0.10, 0.20, 0.30, 0.40]

for consulta in consultas:

    print("\n" + "=" * 65)
    print(f"CONSULTA: {consulta}")
    print("=" * 65)

    categoria = agent.identificar_intencion(consulta)

    print(f"Intención: {categoria}")

    if categoria in {
        "respuesta_invalida",
        "json_invalido",
        "ninguna"
    }:
        print("No se puede realizar la recuperación.")
        continue

    for umbral in umbrales:

        resultados = memory.buscar_conocimientos_hibridos(
            consulta=consulta,
            categoria=categoria,
            limite=4,
            umbral=umbral
        )

        print(f"\nUMBRAL: {umbral}")
        print(f"Conocimientos recuperados: {len(resultados)}")

        for resultado in resultados:
            print(
                f"- {resultado['categoria']}: "
                f"{resultado['contenido']} "
                f"({resultado['similitud']:.4f})"
            )
