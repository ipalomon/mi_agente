
"""Gestión de memoria persistente del agente."""

import json
from pathlib import Path


class Memory:

    def __init__(self, archivo: str = "data/conversation.json") -> None:
        self.archivo = Path(archivo)

    def cargar(self) -> list[dict]:
        """Recupera el historial almacenado en el archivo JSON."""

        if not self.archivo.exists():
            return []

        try:
            with self.archivo.open("r", encoding="utf-8") as fichero:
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

    def guardar(self, mensajes: list[dict]) -> None:
        """Guarda el historial en un archivo JSON."""

        self.archivo.parent.mkdir(parents=True, exist_ok=True)

        temporal = self.archivo.with_suffix(".tmp")

        with temporal.open("w", encoding="utf-8") as fichero:
            json.dump(
                mensajes,
                fichero,
                ensure_ascii=False,
                indent=2
            )

        temporal.replace(self.archivo)
