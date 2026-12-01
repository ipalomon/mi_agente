
"""Gestión de memoria persistente del agente."""

import json
from pathlib import Path
from datetime import datetime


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

        nuevo_conocimiento = {
            "categoria": categoria,
            "contenido": contenido,
            "fecha": datetime.now().astimezone().isoformat()
        }

        conocimientos.append(nuevo_conocimiento)

        self.guardar(self.archivo_conocimientos, conocimientos)

