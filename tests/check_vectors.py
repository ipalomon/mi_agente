import math


def cosine_similarity(vector_a, vector_b):
    """Calcula la similitud del coseno entre dos vectores."""

    dot_product = sum(a * b for a, b in zip(vector_a, vector_b, strict=True))

    norm_a = math.sqrt(sum(a**2 for a in vector_a))
    norm_b = math.sqrt(sum(b**2 for b in vector_b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot_product / (norm_a * norm_b)


# Dos vectores con direcciones similares.
vector_a = [1, 2, 3]
vector_b = [2, 4, 6]

result = cosine_similarity(vector_a, vector_b)

print(f"Similitud: {result:.4f}")
