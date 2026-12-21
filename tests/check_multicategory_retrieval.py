import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory

memory = Memory()

query = "¿Cómo se relacionan mi proyecto, Python y Groq?"

categories = ["proyecto", "tecnologia", "proveedor"]

results = memory.search_knowledge_by_categories(
    query=query, categories=categories, limit_per_category=1, threshold=0.20
)

print("\nConocimientos recuperados:")

for result in results:
    print(f"\nCategoría: {result['category']}")
    print(f"Conocimiento: {result['content']}")
    print(f"Similitud: {result['similarity']:.4f}")
    print(f"Coincide categoría: {result['category_match']}")
