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