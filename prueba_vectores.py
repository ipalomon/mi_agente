
import math


def similitud_coseno(vector_a, vector_b):
    """Calcula la similitud del coseno entre dos vectores."""

    producto_escalar = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    norma_a = math.sqrt(sum(a ** 2 for a in vector_a))
    norma_b = math.sqrt(sum(b ** 2 for b in vector_b))

    if norma_a == 0 or norma_b == 0:
        return 0.0

    return producto_escalar / (norma_a * norma_b)


# Dos vectores con direcciones similares.
vector_a = [1, 2, 3]
vector_b = [2, 4, 6]

resultado = similitud_coseno(vector_a, vector_b)

print(f"Similitud: {resultado:.4f}")
