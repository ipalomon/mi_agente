
"""Gestión de memoria persistente del agente."""

import json
from pathlib import Path
from datetime import datetime
from sentence_transformers import SentenceTransformer, util



class Memory:

    def __init__(
        self, 
        archivo: str = "data/conversation.json",
        archivo_conocimientos: str = "data/knowledge.json",
    ) -> None:

        """Memoria de conversación del agente."""
        self.archivo = Path(archivo)
        """Memoria de conocimientos del agente."""
        self.archivo_conocimientos = Path(archivo_conocimientos)

        # Modelo encargado de convertir textos en embeddings.
        self.modelo_embeddings = SentenceTransformer(
            "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        )

    def cargar(self, archivo: Path) -> list[dict]:
        """Recupera el historial almacenado en el archivo JSON."""

        if not archivo.exists():
            return []

        try:
            with archivo.open(
                "r",
                 encoding="utf-8"
                ) as fichero:
                contenido = fichero.read().strip()

            if not contenido:
                return []

            datos = json.loads(contenido)

            if not isinstance(datos, list):
                raise ValueError(
                    "El archivo de memoria no contiene una lista."
                )

            return datos

        except json.JSONDecodeError:
            print("[MEMORIA] JSON dañado. Se inicia sin historial.")
            return []

    def guardar(self, archivo: Path, datos: list[dict]) -> None:
        """Guarda datos en un archivo JSON."""

        # Utilizamos el archivo recibido como parámetro.
        archivo.parent.mkdir(parents=True, exist_ok=True)

        temporal = archivo.with_suffix(".tmp")

        with temporal.open("w", encoding="utf-8") as fichero:
            json.dump(
                datos,
                fichero,
                ensure_ascii=False,
                indent=2
            )

        temporal.replace(archivo)

    # MÉTODOS DE CONVERSACIÓN.
    def cargar_conversacion(self) -> list[dict]:
        return self.cargar(self.archivo)

    def guardar_conversacion(self, mensajes: list[dict]) -> None:
        self.guardar(self.archivo, mensajes)

    # MÉTODOS DE CONOCIMIENTOS.
    def cargar_conocimientos(self) -> list[dict]:
        return self.cargar(self.archivo_conocimientos)


    def guardar_conocimiento(
        self,
        categoria: str,
        contenido: str
    ) -> None:

        conocimientos = self.cargar_conocimientos()

        # Evitamos duplicados.
        for conocimiento in conocimientos:
            if (
                conocimiento.get("categoria", "").lower() == categoria.lower()
                and conocimiento.get("contenido", "").lower() == contenido.lower()
            ):
                return

        # Generamos el embedding del contenido.
        embedding = self.generar_embedding(contenido)

        nuevo_conocimiento = {
            "categoria": categoria,
            "contenido": contenido,
            "fecha": datetime.now().astimezone().isoformat(),
            "embedding": embedding
        }

        conocimientos.append(nuevo_conocimiento)

        self.guardar(self.archivo_conocimientos, conocimientos)


    def generar_embedding(self, texto: str) -> list[float]:
        """Convierte un texto en un vector de 384 dimensiones."""

        embedding = self.modelo_embeddings.encode(texto)

        return embedding.tolist()

    def generar_embeddings_pendientes(self) -> int:
        """Genera embeddings para los conocimientos que todavía no los tienen."""

        conocimientos = self.cargar_conocimientos()
        actualizados = 0

        for conocimiento in conocimientos:

            embedding = conocimiento.get("embedding")

            # Comprobamos si el embedding existe y tiene 384 dimensiones.
            if isinstance(embedding, list) and len(embedding) == 384:
                continue

            contenido = conocimiento.get("contenido")

            # No intentamos generar un vector si falta el contenido.
            if not isinstance(contenido, str) or not contenido.strip():
                continue

            conocimiento["embedding"] = self.generar_embedding(contenido)
            actualizados += 1

        # Solo guardamos el archivo si hemos generado algún embedding.
        if actualizados:
            self.guardar(self.archivo_conocimientos, conocimientos)

        return actualizados

    def buscar_conocimientos_semanticos(
        self,
        consulta: str,
        limite: int = 3
    ) -> list[dict]:

        """Busca conocimientos ordenados por similitud semántica."""

        if not consulta.strip():
            return []

        conocimientos = self.cargar_conocimientos()

        # Generamos el embedding de la pregunta.
        embedding_consulta = self.generar_embedding(consulta)

        resultados = []

        for conocimiento in conocimientos:

            embedding = conocimiento.get("embedding")

            # Ignoramos conocimientos sin un embedding válido.
            if not isinstance(embedding, list) or len(embedding) != 384:
                continue

            # Calculamos la similitud coseno.
            similitud = util.cos_sim(
                embedding_consulta,
                embedding
            ).item()

            resultados.append({
                "categoria": conocimiento["categoria"],
                "contenido": conocimiento["contenido"],
                "similitud": similitud
            })

        # Ordenamos de mayor a menor similitud.
        resultados.sort(
            key=lambda x: x["similitud"],
            reverse=True
        )

        return resultados[:limite]
  
    def buscar_conocimientos_hibridos(
        self,
        consulta: str,
        categoria: str,
        limite: int = 3,
        umbral: float = 0.20
    ) -> list[dict]:
        """Combina intención y similitud semántica con un mecanismo de respaldo."""

        if not consulta.strip() or not categoria.strip():
            return []

        conocimientos = self.cargar_conocimientos()
        embedding_consulta = self.generar_embedding(consulta)

        resultados = []

        # 1. Calculamos la similitud de todos los conocimientos válidos.
        for conocimiento in conocimientos:

            embedding = conocimiento.get("embedding")

            if not isinstance(embedding, list) or len(embedding) != 384:
                continue

            similitud = util.cos_sim(
                embedding_consulta,
                embedding
            ).item()

            coincide_categoria = (
                conocimiento.get("categoria", "").strip().lower()
                == categoria.strip().lower()
            )

            resultados.append({
                "categoria": conocimiento["categoria"],
                "contenido": conocimiento["contenido"],
                "similitud": similitud,
                "coincide_categoria": coincide_categoria
            })

        # 2. Aplicamos el umbral mínimo de similitud.
        resultados_filtrados = [
            resultado
            for resultado in resultados
            if resultado["similitud"] >= umbral
        ]

        # 3. Comprobamos si queda algún conocimiento de la categoría buscada.
        existe_categoria = any(
            resultado["coincide_categoria"]
            for resultado in resultados_filtrados
        )

        # 4. Si no queda ninguno, recuperamos el mejor
        # de esa categoría, siempre que supere el mínimo.
        if not existe_categoria:

            conocimientos_categoria = [
                resultado
                for resultado in resultados
                if resultado["coincide_categoria"]
                and resultado["similitud"] >= 0.05
            ]

            if conocimientos_categoria:
                mejor_conocimiento = max(
                    conocimientos_categoria,
                    key=lambda x: x["similitud"]
                )

                resultados_filtrados.append(mejor_conocimiento)

        # 5. Priorizamos la categoría y después la similitud.
        resultados_filtrados.sort(
            key=lambda x: (
                x["coincide_categoria"],
                x["similitud"]
            ),
            reverse=True
        )

        return resultados_filtrados[:limite]

    def buscar_conocimientos_por_categorias(
        self,
        consulta: str,
        categorias: list[str],
        limite_por_categoria: int = 1,
        umbral: float = 0.20
    ) -> list[dict]:
        """Recupera conocimientos para varias categorías."""

        if not consulta.strip() or not categorias:
            return []

        resultados = []

        for categoria in categorias:

            conocimientos = self.buscar_conocimientos_hibridos(
                consulta=consulta,
                categoria=categoria,
                limite=limite_por_categoria,
                umbral=umbral
            )

            for conocimiento in conocimientos:

                # Evitamos recuperar el mismo conocimiento dos veces.
                duplicado = any(
                    resultado["categoria"] == conocimiento["categoria"]
                    and resultado["contenido"] == conocimiento["contenido"]
                    for resultado in resultados
                )

                if not duplicado:
                    resultados.append(conocimiento)

        return resultados

