
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory

memory = Memory()

consulta = "¿Cómo se relacionan mi proyecto, Python y Groq?"

categorias = [
    "proyecto",
    "tecnologia",
    "proveedor"
]

resultados = memory.buscar_conocimientos_por_categorias(
    consulta=consulta,
    categorias=categorias,
    limite_por_categoria=1,
    umbral=0.20
)

print("\nConocimientos recuperados:")

for resultado in resultados:
    print(f"\nCategoría: {resultado['categoria']}")
    print(f"Conocimiento: {resultado['contenido']}")
    print(f"Similitud: {resultado['similitud']:.4f}")
    print(f"Coincide categoría: {resultado['coincide_categoria']}")
