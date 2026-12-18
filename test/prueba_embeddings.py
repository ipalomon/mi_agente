
from sentence_transformers import SentenceTransformer, util

# Cargamos el modelo multilingüe.
modelo = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)

# Tres frases para comparar.
frases = [
    "Estoy desarrollando un agente de inteligencia artificial.",
    "Estoy construyendo un asistente IA.",
    "Me gusta cocinar paella."
]

# Convertimos las frases en embeddings.
embeddings = modelo.encode(frases, convert_to_tensor=True)

# Calculamos la matriz de similitud del coseno.
similitudes = util.cos_sim(embeddings, embeddings)

# Mostramos las comparaciones.
for i in range(len(frases)):
    for j in range(i + 1, len(frases)):
        puntuacion = similitudes[i][j].item()

        print(f"\nFrase A: {frases[i]}")
        print(f"Frase B: {frases[j]}")
        print(f"Similitud: {puntuacion:.4f}")
