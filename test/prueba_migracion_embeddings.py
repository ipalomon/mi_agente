import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory


memory = Memory()

# Generamos los embeddings que falten.
actualizados = memory.generar_embeddings_pendientes()

print(f"\nEmbeddings generados: {actualizados}")

# Volvemos a cargar los conocimientos para comprobar el resultado.
conocimientos = memory.cargar_conocimientos()

print("\nComprobación de conocimientos:")

for conocimiento in conocimientos:

    contenido = conocimiento["contenido"]
    embedding = conocimiento.get("embedding")

    dimensiones = len(embedding) if isinstance(embedding, list) else 0

    print(f"\nConocimiento: {contenido}")
    print(f"Dimensiones: {dimensiones}")

    if dimensiones == 384:
        print("Estado: CORRECTO")
    else:
        print("Estado: INCORRECTO")