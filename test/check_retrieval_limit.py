import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory


def main():
    memory = Memory()

    queries = [
        {
            "query": "¿En qué estoy trabajando actualmente?",
            "category": "proyecto",
        },
        {
            "query": "¿Cuál es mi proyecto?",
            "category": "proyecto",
        },
        {
            "query": "¿Qué lenguaje de programación estoy utilizando?",
            "category": "tecnologia",
        },
        {
            "query": "¿Qué empresa proporciona mi modelo de lenguaje?",
            "category": "proveedor",
        },
        {
            "query": "¿Qué quiero aprender para mejorar la memoria de mi agente?",
            "category": "objetivo",
        },
    ]

    limits = [1, 2, 3]

    for query in queries:
        print("\n" + "=" * 70)
        print(f"CONSULTA: {query['query']}")
        print(f"CATEGORÍA: {query['category']}")
        print("=" * 70)

        for limit in limits:
            results = memory.search_hybrid_knowledge(
                query=query["query"],
                category=query["category"],
                limit=limit,
                threshold=0.20,
            )

            print(f"\n--- LIMITE = {limit} ---")

            if not results:
                print("Sin resultados.")
                continue

            for result in results:
                print(
                    f"Categoría: {result['category']} | "
                    f"Similitud: {result['similarity']:.4f} | "
                    f"Coincide categoría: "
                    f"{result['category_match']} | "
                    f"Contenido: {result['content']}"
                )


if __name__ == "__main__":
    main()
