"""Gestión de memoria persistente del agente."""

import json
import logging
from datetime import datetime
from pathlib import Path

from sentence_transformers import SentenceTransformer, util

logger = logging.getLogger(__name__)


class Memory:
    def __init__(
        self,
        conversation_file: str = "data/conversation.json",
        knowledge_file: str = "data/knowledge.json",
    ) -> None:
        """Memoria de conversación del agente."""
        self.conversation_file = Path(conversation_file)
        """Memoria de conocimientos del agente."""
        self.knowledge_file = Path(knowledge_file)

        # Modelo encargado de convertir textos en embeddings.
        self.embedding_model = SentenceTransformer(
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )

    def load(self, path: Path) -> list[dict]:
        """Recupera el historial almacenado en el archivo JSON."""

        if not path.exists():
            return []

        try:
            with path.open("r", encoding="utf-8") as file:
                content = file.read().strip()

            if not content:
                return []

            data = json.loads(content)

            if not isinstance(data, list):
                raise ValueError("El archivo de memoria no contiene una lista.")

            return data

        except json.JSONDecodeError:
            logger.warning("JSON dañado. Se inicia sin historial.")
            return []

    def save(self, path: Path, data: list[dict]) -> None:
        """Guarda datos en un archivo JSON."""

        # Utilizamos el archivo recibido como parámetro.
        path.parent.mkdir(parents=True, exist_ok=True)

        temp_path = path.with_suffix(".tmp")

        with temp_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

        temp_path.replace(path)

    # MÉTODOS DE CONVERSACIÓN.
    def load_conversation(self) -> list[dict]:
        return self.load(self.conversation_file)

    def save_conversation(self, messages: list[dict]) -> None:
        self.save(self.conversation_file, messages)

    # MÉTODOS DE CONOCIMIENTOS.
    def load_knowledge(self) -> list[dict]:
        return self.load(self.knowledge_file)

    def save_knowledge_item(self, category: str, content: str) -> None:

        knowledge_items = self.load_knowledge()

        # Evitamos duplicados.
        for knowledge_item in knowledge_items:
            if (
                knowledge_item.get("category", "").lower() == category.lower()
                and knowledge_item.get("content", "").lower() == content.lower()
            ):
                return

        # Generamos el embedding del contenido.
        embedding = self.generate_embedding(content)

        new_knowledge_item = {
            "category": category,
            "content": content,
            "date": datetime.now().astimezone().isoformat(),
            "embedding": embedding,
        }

        knowledge_items.append(new_knowledge_item)

        self.save(self.knowledge_file, knowledge_items)

    def generate_embedding(self, text: str) -> list[float]:
        """Convierte un texto en un vector de 384 dimensiones."""

        embedding = self.embedding_model.encode(text)

        return embedding.tolist()

    def generate_pending_embeddings(self) -> int:
        """Genera embeddings para los conocimientos que todavía no los tienen."""

        knowledge_items = self.load_knowledge()
        updated_count = 0

        for knowledge_item in knowledge_items:
            embedding = knowledge_item.get("embedding")

            # Comprobamos si el embedding existe y tiene 384 dimensiones.
            if isinstance(embedding, list) and len(embedding) == 384:
                continue

            content = knowledge_item.get("content")

            # No intentamos generar un vector si falta el contenido.
            if not isinstance(content, str) or not content.strip():
                continue

            knowledge_item["embedding"] = self.generate_embedding(content)
            updated_count += 1

        # Solo guardamos el archivo si hemos generado algún embedding.
        if updated_count:
            self.save(self.knowledge_file, knowledge_items)

        return updated_count

    def search_semantic_knowledge(
        self, query: str, limit: int = 3
    ) -> list[dict]:
        """Busca conocimientos ordenados por similitud semántica."""

        if not query.strip():
            return []

        knowledge_items = self.load_knowledge()

        # Generamos el embedding de la pregunta.
        query_embedding = self.generate_embedding(query)

        results = []

        for knowledge_item in knowledge_items:
            embedding = knowledge_item.get("embedding")

            # Ignoramos conocimientos sin un embedding válido.
            if not isinstance(embedding, list) or len(embedding) != 384:
                continue

            # Calculamos la similitud coseno.
            similarity = util.cos_sim(query_embedding, embedding).item()

            results.append(
                {
                    "category": knowledge_item["category"],
                    "content": knowledge_item["content"],
                    "similarity": similarity,
                }
            )

        # Ordenamos de mayor a menor similitud.
        results.sort(key=lambda x: x["similarity"], reverse=True)

        return results[:limit]

    def search_hybrid_knowledge(
        self, query: str, category: str, limit: int = 3, threshold: float = 0.20
    ) -> list[dict]:
        """Combina intención y similitud semántica con un mecanismo de respaldo."""

        if not query.strip() or not category.strip():
            return []

        knowledge_items = self.load_knowledge()
        query_embedding = self.generate_embedding(query)

        results = []

        # 1. Calculamos la similitud de todos los conocimientos válidos.
        for knowledge_item in knowledge_items:
            embedding = knowledge_item.get("embedding")

            if not isinstance(embedding, list) or len(embedding) != 384:
                continue

            similarity = util.cos_sim(query_embedding, embedding).item()

            category_match = (
                knowledge_item.get("category", "").strip().lower()
                == category.strip().lower()
            )

            results.append(
                {
                    "category": knowledge_item["category"],
                    "content": knowledge_item["content"],
                    "similarity": similarity,
                    "category_match": category_match,
                }
            )

        # 2. Solo entran conocimientos de la categoría pedida que superan
        # el umbral. El resto, aunque se parezca más a la consulta, se queda fuera.
        filtered_results = [
            result
            for result in results
            if result["category_match"] and result["similarity"] >= threshold
        ]

        # 3. Si la categoría no alcanza el umbral normal, recuperamos
        # el mejor de esa misma categoría si supera el mínimo de respaldo.
        if not filtered_results:
            category_items = [
                result
                for result in results
                if result["category_match"] and result["similarity"] >= 0.05
            ]

            if category_items:
                best_item = max(
                    category_items, key=lambda x: x["similarity"]
                )

                filtered_results.append(best_item)

        # 4. Dentro de la categoría, ordenamos por similitud.
        filtered_results.sort(key=lambda x: x["similarity"], reverse=True)

        return filtered_results[:limit]

    def search_knowledge_by_categories(
        self,
        query: str,
        categories: list[str],
        limit_per_category: int = 1,
        threshold: float = 0.20,
    ) -> list[dict]:
        """Recupera conocimientos para varias categorías."""

        if not query.strip() or not categories:
            return []

        results = []

        for category in categories:
            knowledge_items = self.search_hybrid_knowledge(
                query=query,
                category=category,
                limit=limit_per_category,
                threshold=threshold,
            )

            for knowledge_item in knowledge_items:
                # Evitamos recuperar el mismo conocimiento dos veces.
                is_duplicate = any(
                    result["category"] == knowledge_item["category"]
                    and result["content"] == knowledge_item["content"]
                    for result in results
                )

                if not is_duplicate:
                    results.append(knowledge_item)

        return results
