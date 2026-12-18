
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory

memory = Memory()

pruebas = [
    {
        "consulta": "¿En qué estoy trabajando actualmente?",
        "categorias": ["proyecto"]
    },
    {
        "consulta": "¿Qué presupuesto necesito para construir una casa?",
        "categorias": ["proyecto"]
    }
]

for prueba in pruebas:

    print("\n" + "=" * 60)
    print("CONSULTA:", prueba["consulta"])
    print("=" * 60)

    resultados = memory.buscar_conocimientos_por_categorias(
        consulta=prueba["consulta"],
        categorias=prueba["categorias"],
        limite_por_categoria=1,
        umbral=0.20
    )

    if not resultados:
        print("No se han recuperado conocimientos.")
        continue

    for resultado in resultados:
        print("Categoría:", resultado["categoria"])
        print("Conocimiento:", resultado["contenido"])
        print(f"Similitud: {resultado['similitud']:.4f}")
        print("Coincide categoría:", resultado["coincide_categoria"])
