> **Nota antigua (no vigente).** Este texto se guardó como apunte de aprendizaje cuando se
> estudiaban los embeddings. Los ejemplos usan FAISS, ChromaDB, LangChain y el SDK `groq`,
> que **no** son los del proyecto. La implementación actual está en `README.md` y
> `resumen_agente.md`: `sentence-transformers` con `paraphrase-multilingual-MiniLM-L12-v2`,
> similitud coseno con `util.cos_sim` y almacenamiento en JSON.

---

 python main.py
Loading weights: 100%|█████████████████████████████████████████████████████████████| 199/199 [00:00<00:00, 2940.87it/s]
Agente listo. Escribe 'salir' para terminar.
Tú: Estoy aprendiendo a utilizar embeddings para mejorar la memoria de mi agente.
Agente: ¡Genial! Los embeddings son una herramienta poderosa para darle a tu agente de IA una “memoria” más rica y semántica. A continuación te explico los conceptos clave y cómo puedes integrarlos en tu proyecto de agente IA escrito en Python.

## 1. ¿Qué son los embeddings?
Los **embeddings** son vectores numéricos de dimensión fija que representan textos (palabras, frases, párrafos o incluso documentos completos) en un espacio vectorial. En ese espacio, la distancia entre dos vectores refleja la similitud semántica: cuanto más cercanos estén, más relacionadas son las ideas que representan.

## 2. ¿Por qué mejoran la memoria del agente?
- **Recuperación basada en similitud**: en lugar de buscar coincidencias exactas de palabras clave, puedes recuperar información relevante mediante similitud de coseno u otras métricas.
- **Contexto dinámico**: el agente puede “recordar” hechos, respuestas anteriores o fragmentos de documentos que tengan sentido semántico con la consulta actual.
- **Escalabilidad**: puedes indexar grandes volúmenes de datos y consultar rápidamente con estructuras como *FAISS*, *Annoy* o *ScaNN*.

## 3. Flujo típico de un agente con embeddings

```
Entrada del usuario → (opcional) pre‑procesamiento → Embedding de la consulta
                 ↘                                            ↙
          Búsqueda en la base de vectores (memoria) → Recupera fragmentos relevantes
                 ↘                                            ↙
   Construcción del prompt (consulta + contexto recuperado) → LLM (Groq) → Respuesta
```

## 4. Pasos concretos para implementarlo en Python

### a) Elegir un modelo de embeddings
Algunas opciones populares (gratuitas o con planes gratuitos) son:

| Modelo | Tamaño del embedding | Comentario |
|--------|----------------------|------------|
| **OpenAI `text-embedding-ada-002`** | 1536 | Muy buena relación calidad‑costo. |
| **Cohere `embed‑english‑v3.0`** | 1024 | Optimizado para texto en inglés, también funciona bien en español. |
| **Sentence‑Transformers (e.g., `all-MiniLM-L6-v2`)** | 384 | Modelo local, sin necesidad de API. |
| **Mistral `mistral-embed` (si está disponible en Groq)** | — | Puede integrarse directamente si Groq lo ofrece. |

### b) Generar embeddings
Ejemplo con **Sentence‑Transformers** (funciona sin conexión a internet una vez instalado):

```python
from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")


def embed_text(text: str):
    return model.encode(text, normalize_embeddings=True)  # vector numpy de 384 dims
```

Si prefieres una API (p. ej., OpenAI):

```python
import openai


def embed_text_openai(text: str):
    resp = openai.embeddings.create(input=text, model="text-embedding-ada-002")
    return resp.data[0].embedding  # lista de 1536 floats
```

### c) Almacenar los embeddings
Para búsquedas rápidas, usa una base vectorial:

#### Opción 1: FAISS (en‑memoria, ideal para prototipos)
```python
import faiss
import numpy as np

dim = 384  # o 1536 según el modelo
index = faiss.IndexFlatL2(
    dim
)  # distancia euclidiana; también puedes usar IndexFlatIP para coseno

# Supongamos que tienes una lista de documentos
docs = ["Primer documento...", "Segundo documento...", ...]
embs = np.stack([embed_text(d) for d in docs])  # shape (N, dim)

index.add(embs)  # agrega los vectores a la base
```

#### Opción 2: **ChromaDB** (persistente, fácil de usar)
```python
from chromadb import Client

client = Client()
collection = client.create_collection(name="memoria_agente")

# Insertar documentos
ids = [f"doc_{i}" for i in range(len(docs))]
collection.add(ids=ids, documents=docs, embeddings=embs.tolist())
```

### d) Recuperar fragmentos relevantes
```python
def retrieve(query: str, k: int = 5):
    q_emb = embed_text(query).reshape(1, -1)  # (1, dim)
    distances, indices = index.search(q_emb, k)  # devuelve k vectores más cercanos
    results = [docs[i] for i in indices[0]]
    return results
```

Con **ChromaDB**:

```python
def retrieve_chroma(query: str, k: int = 5):
    results = collection.query(query_texts=[query], n_results=k)
    return results["documents"][0]  # lista de documentos
```

### e) Construir el prompt para el LLM
Combina la consulta del usuario con los fragmentos recuperados:

```python
def build_prompt(user_query: str, context: list[str]) -> str:
    context_str = "\n".join(f"- {c}" for c in context)
    prompt = f"""Eres un asistente inteligente. Usa la siguiente información como contexto para responder al usuario.

Contexto:
{context_str}

Pregunta del usuario:
{user_query}

Respuesta:"""
    return prompt
```

Luego envías el `prompt` a tu modelo Groq:

```python
import groq  # asumiendo que tienes el SDK


def get_response(prompt: str):
    resp = groq.ChatCompletion.create(
        model="llama3-70b-8192",  # ejemplo
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content
```

## 5. Buenas prácticas

1. **Normaliza los embeddings** (vector unitario) si vas a usar similitud de coseno; muchas bibliotecas (FAISS con `IndexFlatIP`) ya lo hacen.
2. **Chunking de documentos**: divide textos largos en fragmentos de 200‑300 palabras para que cada embedding sea manejable y la recuperación sea más precisa.
3. **Actualiza la memoria**: cuando el agente genera nueva información útil, crea un embedding y añádelo a la base para que esté disponible en consultas futuras.
4. **Filtrado por fecha** (si es relevante): guarda metadatos como `timestamp` y filtra antes de la búsqueda para evitar información obsoleta.
5. **Limita el número de fragmentos** en el prompt (p. ej., 3‑5) para no exceder el límite de tokens del modelo y mantener respuestas concisas.

## 6. Ejemplo completo (esqueleto)

```python
# 1. Preparar modelo de embeddings
from sentence_transformers import SentenceTransformer

embed_model = SentenceTransformer("all-MiniLM-L6-v2")


def embed(text):
    return embed_model.encode(text, normalize_embeddings=True)


# 2. Inicializar FAISS
import faiss, numpy as np

dim = 384
index = faiss.IndexFlatIP(dim)

# 3. Cargar documentos y crear índice
docs = [
    "El agente IA puede acceder a la fecha y hora actuales mediante la herramienta obtener_fecha_hora.",
    "Para hacer cálculos, se utiliza la herramienta calcular, que soporta + - * / // % ** y paréntesis.",
    # ... más documentos ...
]
embs = np.stack([embed(d) for d in docs])
index.add(embs)


# 4. Función de consulta
def answer(user_query):
    q_emb = embed(user_query).reshape(1, -1)
    D, I = index.search(q_emb, k=3)
    context = [docs[i] for i in I[0]]
    prompt = build_prompt(user_query, context)
    return get_response(prompt)


# Uso
print(answer("¿Cómo obtengo la hora actual dentro del agente?"))
```

## 7. Próximos pasos que podrías explorar

- **RAG (Retrieval‑Augmented Generation)** avanzado con pipelines de *LangChain* o *LlamaIndex* (ambos soportan embeddings, bases vectoriales y orquestación de prompts).
- **Fine‑tuning de embeddings** con tus propios datos para que capten mejor la terminología de tu dominio.
- **Persistencia en la nube** (e.g., Pinecone, Weaviate, Qdrant) si tu agente necesita escalar a millones de documentos.
- **Evaluación de calidad**: usa métricas como *Recall@k* o *Mean Reciprocal Rank* para medir qué tan bien la memoria recupera la información esperada.

---

### Resumen rápido
1. **Genera embeddings** de tus documentos o de la conversación del usuario.
2. **Almacénalos** en una base vectorial (FAISS, ChromaDB, Pinecone, etc.).
3. **Recupera** los fragmentos más similares al query del usuario.
4. **Incorpora** esos fragmentos en el prompt que envías a tu LLM (Groq).
5. **Respuesta** del LLM → agente más informado y contextualizado.

Con estos pasos podrás dotar a tu agente de una memoria semántica que le permitirá dar respuestas más precisas, coherentes y contextualmente relevantes. ¡Éxitos con tu implementación! 🚀