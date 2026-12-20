"""Pruebas del sistema de memoria persistente."""

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from memory import Memory


# Utilizamos archivos independientes para no modificar
# las conversaciones ni los conocimientos reales del agente.
memory = Memory(
    conversation_file=str(ROOT_DIR / "data" / "test_conversation.json"),
    knowledge_file=str(ROOT_DIR / "data" / "test_knowledge.json"),
)


def test_save_and_load_conversation():
    print("\nTEST 1: Memoria conversacional")

    messages = [
        {"role": "user", "content": "Hola, soy Carlos."},
        {"role": "assistant", "content": "¡Hola, Carlos!"},
    ]

    memory.save_conversation(messages)
    result = memory.load_conversation()

    assert result == messages

    print("[OK] Conversación guardada y recuperada.")


def test_save_and_load_knowledge():
    print("\nTEST 2: Memoria de conocimientos")

    memory.save_knowledge_item("proyecto", "Desarrollo un agente IA en Python.")

    memory.save_knowledge_item("proveedor", "Utilizo Groq como proveedor LLM.")

    knowledge_items = memory.load_knowledge()

    assert len(knowledge_items) == 2

    assert knowledge_items[0]["category"] == "proyecto"
    assert knowledge_items[1]["category"] == "proveedor"

    print("[OK] Conocimientos guardados y recuperados.")


def test_avoid_duplicates():
    print("\nTEST 3: Control de duplicados")

    memory.save_knowledge_item("proyecto", "Desarrollo un agente IA en Python.")

    knowledge_items = memory.load_knowledge()

    assert len(knowledge_items) == 2

    print("[OK] No se han guardado conocimientos duplicados.")


def test_json_files():
    print("\nTEST 4: Comprobación de archivos")

    conversation_file = ROOT_DIR / "data" / "test_conversation.json"
    knowledge_file = ROOT_DIR / "data" / "test_knowledge.json"

    assert conversation_file.exists()
    assert knowledge_file.exists()

    # Comprobamos que ambos archivos contienen JSON válido.
    with conversation_file.open("r", encoding="utf-8") as file:
        json.load(file)

    with knowledge_file.open("r", encoding="utf-8") as file:
        json.load(file)

    print("[OK] Los dos archivos JSON existen y son válidos.")


def test_missing_file():
    print("\nTEST 5: Archivo inexistente")

    empty_memory = Memory(
        conversation_file=str(ROOT_DIR / "data" / "no_existe.json"),
        knowledge_file=str(ROOT_DIR / "data" / "no_existe_knowledge.json"),
    )

    assert empty_memory.load_conversation() == []
    assert empty_memory.load_knowledge() == []

    print("[OK] Los archivos inexistentes devuelven listas vacías.")


def run_tests():
    print("=" * 50)
    print("PRUEBAS DEL SISTEMA DE MEMORIA")
    print("=" * 50)

    tests = [
        test_save_and_load_conversation,
        test_save_and_load_knowledge,
        test_avoid_duplicates,
        test_json_files,
        test_missing_file,
    ]

    errors = 0

    for test in tests:
        try:
            test()
        except Exception as error:
            errors += 1
            print(f"[ERROR] {test.__name__}: {error}")

    print("\n" + "=" * 50)
    print(f"RESULTADO: {len(tests) - errors}/{len(tests)} pruebas superadas.")
    print("=" * 50)


if __name__ == "__main__":
    run_tests()
