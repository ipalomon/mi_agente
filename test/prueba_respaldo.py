
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory

memory = Memory()

consultas = [
    {
        "consulta": "¿En qué estoy trabajando actualmente?",
        "categoria": "proyecto"
    },
    {
        "consulta": "¿Cuál es mi proyecto?",
        "categoria": "proyecto"
    },
    {
        "consulta": "¿Qué lenguaje de programación estoy utilizando?",
        "categoria": "tecnologia"
    },
    {
        "consulta": "¿Qué empresa proporciona mi modelo de lenguaje?",
        "categoria": "proveedor"
    },
    {
        "consulta": "¿Qué quiero aprender para mejorar la memoria de mi agente?",
        "categoria": "objetivo"
    }
]

for prueba in consultas:
    print("\n" + "=" * 60)
    print("Consulta:", prueba["consulta"])
    print("Categoría:", prueba["categoria"])

    resultados = memory.buscar_conocimientos_hibridos(
        consulta=prueba["consulta"],
        categoria=prueba["categoria"],
        limite=3,
        umbral=0.20
    )

    for resultado in resultados:
        print(
            f"{resultado['categoria']} | "
            f"Similitud: {resultado['similitud']:.4f} | "
            f"Coincide categoría: {resultado['coincide_categoria']} | "
            f"{resultado['contenido']}"
        )
