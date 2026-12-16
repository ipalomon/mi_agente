
from memory import Memory
from agent import Agent


memory = Memory()
agent = Agent()

consultas = [
    "¿En qué estoy trabajando actualmente?",
    "¿Cuál es mi proyecto?",
    "¿Qué proyecto estoy desarrollando?",
    "¿Qué lenguaje de programación estoy utilizando?",
    "¿Qué empresa proporciona mi modelo de lenguaje?",
    "¿Qué quiero aprender para mejorar la memoria de mi agente?"
]

for consulta in consultas:

    print("\n" + "=" * 60)
    print(f"CONSULTA: {consulta}")
    print("=" * 60)

    # Identificamos la intención de la consulta.
    categoria = agent.identificar_intencion(consulta)

    print(f"Categoría identificada: {categoria}")

    if categoria in {
        "respuesta_invalida",
        "json_invalido",
        "ninguna"
    }:
        print("No se puede realizar la recuperación híbrida.")
        continue

    resultados = memory.buscar_conocimientos_hibridos(
        consulta=consulta,
        categoria=categoria,
        limite=4
    )

    for resultado in resultados:

        print(f"\nCategoría: {resultado['categoria']}")
        print(f"Conocimiento: {resultado['contenido']}")
        print(f"Similitud: {resultado['similitud']:.4f}")
        print(f"Coincide categoría: {resultado['coincide_categoria']}")
