from memory import Memory

memoria = Memory()

texto = "Estoy desarrollando un agente de inteligencia artificial."

embedding = memoria.generar_embedding(texto)

print("Texto:", texto)
print("Dimensiones:", len(embedding))
print("Primeros 5 valores:", embedding[:5])