# Mapa de renombrado a inglés (mi_agente)

Reglas: se traducen **identificadores** (clases, funciones, variables, atributos, claves de diccionario y nombres de archivos .py).
Los comentarios, docstrings, textos de `print` y los **valores de datos** (`"proyecto"`, `"tecnologia"`, `"proveedor"`, `"herramienta"`, `"preferencia"`, `"objetivo"`) siguen en español.

## agent.py
| Antes | Después |
|---|---|
| `MAX_ITERACIONES` | `MAX_ITERATIONS` |
| `ejecutar_herramienta` | `execute_tool` |
| `Agent.mensajes` | `Agent.messages` |
| `Agent.conocimientos` | `Agent.knowledge_items` |
| `Agent._bucle()` | `Agent._loop()` |
| `guardar_conocimientos(mensaje)` | `save_knowledge(message)` |
| `identificar_conocimientos(mensaje)` | `identify_knowledge(message)` |
| `identificar_intencion(consulta)` | `identify_intent(query)` |
| `recuperar_conocimientos(consulta)` | `retrieve_knowledge(query)` |

## memory.py
| Antes | Después |
|---|---|
| `Memory(archivo=, archivo_conocimientos=)` | `Memory(conversation_file=, knowledge_file=)` |
| `guardar_conversacion` / `cargar_conversacion` | `save_conversation` / `load_conversation` |
| `guardar_conocimiento(categoria, contenido)` | `save_knowledge_item(category, content)` |
| `cargar_conocimientos` | `load_knowledge` |
| `generar_embedding` | `generate_embedding` |
| `generar_embeddings_pendientes` | `generate_pending_embeddings` |
| `buscar_conocimientos_semanticos(consulta, limite)` | `search_semantic_knowledge(query, limit)` |
| `buscar_conocimientos_hibridos(consulta, categoria, limite, umbral)` | `search_hybrid_knowledge(query, category, limit, threshold)` |
| `buscar_conocimientos_por_categorias(consulta, categorias, limite_por_categoria, umbral)` | `search_knowledge_by_categories(query, categories, limit_per_category, threshold)` |

## Claves de diccionario (conocimientos y resultados)
`categoria`→`category`, `contenido`→`content`, `similitud`→`similarity`, `coincide_categoria`→`category_match` (`embedding` no cambia).

## Herramientas (catálogo OPENAI_TOOLS y prompts)
| Antes | Después |
|---|---|
| `calcular` (parámetro `expresion`) | `calculate` (`expression`) |
| `buscar_web` (parámetro `consulta`) | `search_web` (`query`) |
| `fecha_hora` | `get_datetime` |

## Archivos
| Antes | Después |
|---|---|
| prueba_embeddings | check_embeddings |
| prueba_fallback | check_fallback_categories |
| prueba_limite_recuperacion | check_retrieval_limit |
| prueba_memory_embeddings | check_memory_embeddings |
| prueba_migracion_embeddings | check_embeddings_migration |
| prueba_recuperacion_hibrida | check_hybrid_retrieval |
| prueba_recuperacion_multicategoria | check_multicategory_retrieval |
| prueba_recuperacion_semantica | check_semantic_retrieval |
| prueba_respaldo | check_hybrid_fallback |
| prueba_umbral_similitud | check_similarity_threshold |
| prueba_vectores | check_vectors |
| test_bucle | test_loop |
| test_guardar_conocimientos | test_save_knowledge |
| test_identificar | test_identify |
| test_memory | test_memory |
| test_recuperar_conocimientos | test_retrieve_knowledge |

## Pendiente de decidir
Los estados que devuelve `identify_intent` (`ninguna`, `respuesta_invalida`, `json_invalido`, `ok`) siguen en español porque no he visto `agent.py`.
