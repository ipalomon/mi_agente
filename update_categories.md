# Cómo añadir o quitar categorías de memoria

Actualmente las categorías son fijas: `proyecto`, `tecnologia`, `proveedor`,
`herramienta`, `preferencia` y `objetivo`. La restricción está en `agent.py`;
`memory.py` no valida categorías y acepta cualquier texto.

## Dónde se definen las categorías

| Lugar | Variable / bloque | Para qué sirve |
| --- | --- | --- |
| `agent.py` | `VALID_CATEGORIES` (línea ~26) | Lista blanca que validan `identify_knowledge()` e `identify_intent()` |
| `agent.py` | `_MEMORY_INSTRUCTIONS` (bloque `CRITERIOS POR CATEGORÍA`) | Prompt con el que el modelo extrae y guarda conocimientos |
| `agent.py` | `instructions`, variable local dentro de `identify_intent()` | Prompt con el que el modelo decide qué categorías recuperar; incluye definiciones y ejemplos |

`VALID_CATEGORIES` se usa en dos sitios:

- En `identify_knowledge()`: si el modelo devuelve una categoría que no está en
  la lista, **se descarta el conocimiento**.
- En `identify_intent()`: si el modelo devuelve una categoría que no está en la
  lista, devuelve `invalid_response`.

## Para añadir una categoría (ejemplo: `ubicacion`)

1. **`agent.py` → `VALID_CATEGORIES`**: añadir el nombre exacto, en minúsculas
   y sin tildes:

   ```python
   VALID_CATEGORIES = frozenset(
       {
           "proyecto",
           "tecnologia",
           "proveedor",
           "herramienta",
           "preferencia",
           "objetivo",
           "ubicacion",
       }
   )
   ```

   Tal como está el código, la comparación es `category.strip().lower()`; no
   quita tildes. Por eso la categoría debe escribirse sin tilde (`ubicacion`,
   no `ubicación`).

2. **`_MEMORY_INSTRUCTIONS`**: añadir su bloque en `CRITERIOS POR CATEGORÍA`:

   ```text
   - ubicacion:
     Ciudad o país donde vive o trabaja el usuario.
     Ejemplo: "Vive en Valencia".
   ```

   Ajusta también los ejemplos si mencionan una categoría que vas a quitar.

3. **`identify_intent()` → prompt `instructions`**: añadir la categoría en la
   lista de definiciones y un ejemplo:

   ```text
   - ubicacion: lugar donde vive o trabaja el usuario.

   Pregunta: ¿Dónde vivo?
   Respuesta: {"categories": ["ubicacion"]}
   ```

   Y en el formato de respuesta final:

   ```text
   {"categories": ["ubicacion"]}
   ```

   Los ejemplos del prompt que usen categorías eliminadas hay que cambiarlos,
   porque el modelo los copia y luego la validación los rechaza.

## Para quitar una categoría (ejemplo: `proveedor`)

1. Quitarla de `VALID_CATEGORIES`.
2. Borrar su bloque en `_MEMORY_INSTRUCTIONS` y cualquier ejemplo o regla que
   la mencione (por ejemplo, la regla de normalización que habla de
   `"Groq como proveedor de LLM"`).
3. Quitarla de las definiciones, reglas y ejemplos de `identify_intent()`.
4. Revisar los sitios que la usan como ejemplo obligatorio: por ejemplo,
   `identify_intent()` menciona `proyecto`, `tecnologia` y `objetivo` en las
   reglas; si quitas una de ellas, hay que reescribir esas frases.

## Qué archivos JSON se ven afectados

### `data/knowledge.json` (datos reales del agente)

Es una lista de objetos con esta forma:

```json
{
  "category": "ubicacion",
  "content": "Vive en Valencia",
  "date": "2026-12-22T...",
  "embedding": [0.013, "..."]
}
```

- **Añadir categoría:** no hay que migrar nada. Los conocimientos nuevos se
  guardarán con la nueva categoría y `save_knowledge_item()` generará su
  embedding automáticamente. Los antiguos siguen igual.
- **Quitar categoría:** los objetos con esa categoría **no se borran solos**.
  Quedan en el archivo, pero `identify_intent()` ya no puede devolver esa
  categoría, así que en el flujo normal de `ask()` no se recuperarán. Tendrás
  que decidir:
  - borrar esos objetos, o
  - reasignar su `"category"` a una categoría existente.
- **Cambiar la categoría de un conocimiento existente:** edita solo el valor
  `"category"`. El `"embedding"` depende del `"content"`, no de la categoría,
  así que no hace falta regenerarlo si no cambias el contenido.
- El archivo no tiene un esquema que imponga categorías; la restricción está en
  el código.
- `data/conversation.json` no tiene categorías y no se ve afectado.
- `data/knowledge.json.bak` es un backup antiguo; no lo usa el agente.

### `evaluacion/datos_semilla/knowledge.json`

Es la semilla del banco de pruebas: contiene un conocimiento por cada una de
las seis categorías actuales, con embeddings de 384 dimensiones.

- **Añadir categoría:** añade un objeto con la nueva categoría. Si lo haces a
  mano, tendrás que generar su embedding; lo más fácil es añadir el objeto sin
  `"embedding"` y ejecutar `Memory.generate_pending_embeddings()` sobre una
  copia, o usar el script con el que se generó la semilla. Un conocimiento sin
  embedding válido no se recupera.
- **Quitar categoría:** elimina su objeto de la semilla o cámbialo de
  categoría; si no, la semilla tendrá datos que el banco ya no puede esperar.

### `evaluacion/banco_preguntas.json`

Aquí las categorías aparecen en campos distintos a los de `data/knowledge.json`:

- `"categorias": ["tecnologia"]`: categorías esperadas por caso.
- `"aprende": {"categoria": "tecnologia", "contiene": "rust"}`: categoría con
  la que debe guardarse un conocimiento.
- `"requiere": ["A01"]`: dependencias entre casos; no cambia por categorías.

Si añades o quitas una categoría, actualiza los casos que la esperan. Ahora
mismo el reparto es:

| Categoría | Casos con `categorias` | Casos con `aprende` |
| --- | --- | --- |
| `proyecto` | M01, M02, M10 | — |
| `tecnologia` | M03, M04, M10, M11, A01, A02 | A01 |
| `proveedor` | M05, M06, M10, M11, A03, A04 | A03 |
| `herramienta` | M07, A05, A06 | A05 |
| `preferencia` | M08 | — |
| `objetivo` | M09 | — |

Si añades una categoría nueva y quieres probarla en el banco, añade un caso (y
su par si es de aprendizaje), por ejemplo:

```json
{
  "id": "A07",
  "grupo": "aprendizaje",
  "pregunta": "Me he mudado a Valencia.",
  "categorias": ["ubicacion"],
  "aprende": {"categoria": "ubicacion", "contiene": "valencia"}
}
```

Los informes de `evaluacion/resultados/` son históricos y están ignorados por
Git; no hace falta tocarlos.

## Otros archivos a revisar

- **`tests/test_agent.py`**: usa `proyecto`, `tecnologia` e `"inventada"` en el
  flujo de `ask()` y en `test_identify_intent`. Si quitas o renombras una
  categoría, actualiza los datos de prueba. Si añades una, el comportamiento de
  `identify_knowledge()` ya la aceptará automáticamente.
- **`tests/test_memory.py`**: usa `proyecto` y `proveedor` como categorías de
  ejemplo; `Memory` no valida, pero conviene alinearlo si las quitas.
- **`tests/test_banco_evaluacion.py`**: usa `tecnologia`, `proyecto`, `objetivo`
  en pruebas de ejemplo del evaluador.
- **Scripts manuales de `tests/`**: `check_fallback_categories.py`,
  `check_hybrid_fallback.py`, `check_hybrid_retrieval.py`,
  `check_multicategory_retrieval.py`, `check_retrieval_limit.py`,
  `check_semantic_retrieval.py`, `check_similarity_threshold.py`,
  `test_identify.py` y `test_retrieve_knowledge.py` contienen categorías
  concretas en sus datos de prueba. Si eliminas una de esas categorías, esos
  scripts fallarán o dejarán de probar lo que deben.
- **Documentación**: `README.md` (secciones 11.1, 11.2 y convenciones de
  nombres) y `resumen_agente.md` (secciones 8, 9 y 14). Ahí hay listas de
  categorías permitidas que habría que actualizar.
- **`evaluacion/LEEME.md`**: no lista categorías, pero si cambias el número de
  casos del banco, actualiza las cifras de “25 casos” y “78 peticiones” en
  `LEEME.md`, `README.md` y `resumen_agente.md`.

## Resumen rápido

**Añadir categoría:** 3 cambios en `agent.py` (`VALID_CATEGORIES`,
`_MEMORY_INSTRUCTIONS` y el prompt local `instructions` de `identify_intent()`)
+ pruebas, semilla y banco si quieres cubrirla. Los JSON existentes no se
rompen; solo guardarán objetos con el nuevo `"category"`.

**Quitar categoría:** los mismos 3 cambios + limpiar o reasignar los objetos de
`data/knowledge.json` y la semilla + actualizar casos del banco y
documentación.
