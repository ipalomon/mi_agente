from sentence_transformers import SentenceTransformer, util

# Cargamos el modelo multilingüe.
model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

# Tres frases para comparar.
sentences = [
    "Estoy desarrollando un agente de inteligencia artificial.",
    "Estoy construyendo un asistente IA.",
    "Me gusta cocinar paella.",
]

# Convertimos las frases en embeddings.
embeddings = model.encode(sentences, convert_to_tensor=True)

# Calculamos la matriz de similitud del coseno.
similarities = util.cos_sim(embeddings, embeddings)

# Mostramos las comparaciones.
for i in range(len(sentences)):
    for j in range(i + 1, len(sentences)):
        score = similarities[i][j].item()

        print(f"\nFrase A: {sentences[i]}")
        print(f"Frase B: {sentences[j]}")
        print(f"Similitud: {score:.4f}")
