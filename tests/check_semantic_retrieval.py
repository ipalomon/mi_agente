import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory


memory = Memory()

"""consultas = [
    "¿En qué estoy trabajando actualmente?",
    "¿Qué lenguaje de programación estoy utilizando?",
    "¿Qué empresa proporciona mi modelo de lenguaje?",
    "¿Qué quiero aprender para mejorar la memoria de mi agente?"
]"""

queries = [
    "¿En qué estoy trabajando actualmente?",
    "¿Cuál es mi proyecto?",
    "¿Qué proyecto estoy desarrollando?",
    "¿Qué lenguaje de programación estoy utilizando?",
    "¿Qué empresa proporciona mi modelo de lenguaje?",
    "¿Qué quiero aprender para mejorar la memoria de mi agente?",
]

for query in queries:
    print("\n" + "=" * 60)
    print(f"CONSULTA: {query}")
    print("=" * 60)

    results = memory.search_semantic_knowledge(query, limit=4)

    for result in results:
        print(f"\nCategoría: {result['category']}")
        print(f"Conocimiento: {result['content']}")
        print(f"Similitud: {result['similarity']:.4f}")
