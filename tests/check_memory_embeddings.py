import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory

memory = Memory()

text = "Estoy desarrollando un agente de inteligencia artificial."

embedding = memory.generate_embedding(text)

print("Texto:", text)
print("Dimensiones:", len(embedding))
print("Primeros 5 valores:", embedding[:5])
