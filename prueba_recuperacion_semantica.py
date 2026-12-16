from memory import Memory


memory = Memory()

"""consultas = [
    "¿En qué estoy trabajando actualmente?",
    "¿Qué lenguaje de programación estoy utilizando?",
    "¿Qué empresa proporciona mi modelo de lenguaje?",
    "¿Qué quiero aprender para mejorar la memoria de mi agente?"
]"""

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

    resultados = memory.buscar_conocimientos_semanticos(
        consulta,
        limite=4
    )

    for resultado in resultados:

        print(f"\nCategoría: {resultado['categoria']}")
        print(f"Conocimiento: {resultado['contenido']}")
        print(f"Similitud: {resultado['similitud']:.4f}")