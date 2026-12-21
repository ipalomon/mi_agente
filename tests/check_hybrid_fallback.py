import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory

memory = Memory()

queries = [
    {"query": "¿En qué estoy trabajando actualmente?", "category": "proyecto"},
    {"query": "¿Cuál es mi proyecto?", "category": "proyecto"},
    {"query": "¿Qué lenguaje de programación estoy utilizando?", "category": "tecnologia"},
    {"query": "¿Qué empresa proporciona mi modelo de lenguaje?", "category": "proveedor"},
    {
        "query": "¿Qué quiero aprender para mejorar la memoria de mi agente?",
        "category": "objetivo",
    },
]

for case in queries:
    print("\n" + "=" * 60)
    print("Consulta:", case["query"])
    print("Categoría:", case["category"])

    results = memory.search_hybrid_knowledge(
        query=case["query"], category=case["category"], limit=3, threshold=0.20
    )

    for result in results:
        print(
            f"{result['category']} | "
            f"Similitud: {result['similarity']:.4f} | "
            f"Coincide categoría: {result['category_match']} | "
            f"{result['content']}"
        )
