import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory

memory = Memory()

cases = [
    {"query": "¿En qué estoy trabajando actualmente?", "categories": ["proyecto"]},
    {"query": "¿Qué presupuesto necesito para construir una casa?", "categories": ["proyecto"]},
]

for case in cases:
    print("\n" + "=" * 60)
    print("CONSULTA:", case["query"])
    print("=" * 60)

    results = memory.search_knowledge_by_categories(
        query=case["query"],
        categories=case["categories"],
        limit_per_category=1,
        threshold=0.20,
    )

    if not results:
        print("No se han recuperado conocimientos.")
        continue

    for result in results:
        print("Categoría:", result["category"])
        print("Conocimiento:", result["content"])
        print(f"Similitud: {result['similarity']:.4f}")
        print("Coincide categoría:", result["category_match"])
