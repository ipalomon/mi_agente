
from memory import Memory

memory = Memory()

consulta = "¿Cómo se relacionan mi proyecto, Python y Groq?"

categorias = [
    "proyecto",
    "tecnologia",
    "proveedor"
]

resultados = memory.buscar_conocimientos_por_categorias(
    consulta=consulta,
    categorias=categorias,
    limite_por_categoria=1,
    umbral=0.20
)

print("\nConocimientos recuperados:")

for resultado in resultados:
    print(f"\nCategoría: {resultado['categoria']}")
    print(f"Conocimiento: {resultado['contenido']}")
    print(f"Similitud: {resultado['similitud']:.4f}")
    print(f"Coincide categoría: {resultado['coincide_categoria']}")
