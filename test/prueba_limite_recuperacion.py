
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory


def main():
    memory = Memory()

    consultas = [
        {
            "consulta": "¿En qué estoy trabajando actualmente?",
            "categoria": "proyecto",
        },
        {
            "consulta": "¿Cuál es mi proyecto?",
            "categoria": "proyecto",
        },
        {
            "consulta": "¿Qué lenguaje de programación estoy utilizando?",
            "categoria": "tecnologia",
        },
        {
            "consulta": "¿Qué empresa proporciona mi modelo de lenguaje?",
            "categoria": "proveedor",
        },
        {
            "consulta": "¿Qué quiero aprender para mejorar la memoria de mi agente?",
            "categoria": "objetivo",
        },
    ]

    limites = [1, 2, 3]

    for consulta in consultas:
        print("\n" + "=" * 70)
        print(f"CONSULTA: {consulta['consulta']}")
        print(f"CATEGORÍA: {consulta['categoria']}")
        print("=" * 70)

        for limite in limites:
            resultados = memory.buscar_conocimientos_hibridos(
                consulta=consulta["consulta"],
                categoria=consulta["categoria"],
                limite=limite,
                umbral=0.20,
            )

            print(f"\n--- LIMITE = {limite} ---")

            if not resultados:
                print("Sin resultados.")
                continue

            for resultado in resultados:
                print(
                    f"Categoría: {resultado['categoria']} | "
                    f"Similitud: {resultado['similitud']:.4f} | "
                    f"Coincide categoría: "
                    f"{resultado['coincide_categoria']} | "
                    f"Contenido: {resultado['contenido']}"
                )


if __name__ == "__main__":
    main()
