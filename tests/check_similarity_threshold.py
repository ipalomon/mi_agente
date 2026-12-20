import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory
from agent import Agent


memory = Memory()
agent = Agent()

queries = [
    "¿En qué estoy trabajando actualmente?",
    "¿Cuál es mi proyecto?",
    "¿Qué lenguaje de programación estoy utilizando?",
    "¿Qué empresa proporciona mi modelo de lenguaje?",
    "¿Qué quiero aprender para mejorar la memoria de mi agente?",
]

thresholds = [0.10, 0.20, 0.30, 0.40]

for query in queries:
    print("\n" + "=" * 65)
    print(f"CONSULTA: {query}")
    print("=" * 65)

    intent = agent.identify_intent(query)

    print(f"Intención: {intent}")

    if intent["status"] != "ok":
        print("No se puede realizar la recuperación.")
        continue

    for threshold in thresholds:
        print(f"\nUMBRAL: {threshold}")

        for category in intent["categories"]:
            results = memory.search_hybrid_knowledge(
                query=query, category=category, limit=4, threshold=threshold
            )

            print(f"Categoría: {category} | Conocimientos recuperados: {len(results)}")

            for result in results:
                print(
                    f"- {result['category']}: "
                    f"{result['content']} "
                    f"({result['similarity']:.4f})"
                )
