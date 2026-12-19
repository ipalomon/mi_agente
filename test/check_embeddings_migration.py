import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory


memory = Memory()

# Generamos los embeddings que falten.
updated_count = memory.generate_pending_embeddings()

print(f"\nEmbeddings generados: {updated_count}")

# Volvemos a cargar los conocimientos para comprobar el resultado.
knowledge_items = memory.load_knowledge()

print("\nComprobación de conocimientos:")

for knowledge_item in knowledge_items:
    content = knowledge_item["content"]
    embedding = knowledge_item.get("embedding")

    dimensiones = len(embedding) if isinstance(embedding, list) else 0

    print(f"\nConocimiento: {content}")
    print(f"Dimensiones: {dimensiones}")

    if dimensiones == 384:
        print("Estado: CORRECTO")
    else:
        print("Estado: INCORRECTO")
