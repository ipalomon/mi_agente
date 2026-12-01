
"""Pruebas del sistema de memoria persistente."""

import json
from pathlib import Path
from memory import Memory


# Utilizamos archivos independientes para no modificar
# las conversaciones ni los conocimientos reales del agente.
memoria = Memory(
    archivo="data/test_conversation.json",
    archivo_conocimientos="data/test_knowledge.json"
)


def test_guardar_y_cargar_conversacion():
    print("\nTEST 1: Memoria conversacional")

    mensajes = [
        {"role": "user", "content": "Hola, soy Carlos."},
        {"role": "assistant", "content": "¡Hola, Carlos!"}
    ]

    memoria.guardar_conversacion(mensajes)
    resultado = memoria.cargar_conversacion()

    assert resultado == mensajes

    print("[OK] Conversación guardada y recuperada.")


def test_guardar_y_cargar_conocimientos():
    print("\nTEST 2: Memoria de conocimientos")

    memoria.guardar_conocimiento(
        "proyecto",
        "Desarrollo un agente IA en Python."
    )

    memoria.guardar_conocimiento(
        "proveedor",
        "Utilizo Groq como proveedor LLM."
    )

    conocimientos = memoria.cargar_conocimientos()

    assert len(conocimientos) == 2

    assert conocimientos[0]["categoria"] == "proyecto"
    assert conocimientos[1]["categoria"] == "proveedor"

    print("[OK] Conocimientos guardados y recuperados.")


def test_evitar_duplicados():
    print("\nTEST 3: Control de duplicados")

    memoria.guardar_conocimiento(
        "proyecto",
        "Desarrollo un agente IA en Python."
    )

    conocimientos = memoria.cargar_conocimientos()

    assert len(conocimientos) == 2

    print("[OK] No se han guardado conocimientos duplicados.")


def test_archivos_json():
    print("\nTEST 4: Comprobación de archivos")

    archivo_conversacion = Path("data/test_conversation.json")
    archivo_conocimientos = Path("data/test_knowledge.json")

    assert archivo_conversacion.exists()
    assert archivo_conocimientos.exists()

    # Comprobamos que ambos archivos contienen JSON válido.
    with archivo_conversacion.open("r", encoding="utf-8") as fichero:
        json.load(fichero)

    with archivo_conocimientos.open("r", encoding="utf-8") as fichero:
        json.load(fichero)

    print("[OK] Los dos archivos JSON existen y son válidos.")


def test_archivo_inexistente():
    print("\nTEST 5: Archivo inexistente")

    memoria_vacia = Memory(
        archivo="data/no_existe.json",
        archivo_conocimientos="data/no_existe_knowledge.json"
    )

    assert memoria_vacia.cargar_conversacion() == []
    assert memoria_vacia.cargar_conocimientos() == []

    print("[OK] Los archivos inexistentes devuelven listas vacías.")


def ejecutar_tests():
    print("=" * 50)
    print("PRUEBAS DEL SISTEMA DE MEMORIA")
    print("=" * 50)

    tests = [
        test_guardar_y_cargar_conversacion,
        test_guardar_y_cargar_conocimientos,
        test_evitar_duplicados,
        test_archivos_json,
        test_archivo_inexistente
    ]

    errores = 0

    for test in tests:
        try:
            test()
        except Exception as error:
            errores += 1
            print(f"[ERROR] {test.__name__}: {error}")

    print("\n" + "=" * 50)
    print(f"RESULTADO: {len(tests) - errores}/{len(tests)} pruebas superadas.")
    print("=" * 50)


if __name__ == "__main__":
    ejecutar_tests()
