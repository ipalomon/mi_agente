"""Migra data/knowledge.json a los nombres de clave en inglés.

categoria -> category, contenido -> content, fecha -> date.
Los embeddings y los valores (proyecto, tecnologia...) no cambian.
Hace una copia de seguridad (.bak) antes de escribir y se puede ejecutar
varias veces sin problema.

Uso:  python migrate_knowledge.py [ruta]      (por defecto data/knowledge.json)
"""

import json
import shutil
import sys
from pathlib import Path

RENAMES = {"categoria": "category", "contenido": "content", "fecha": "date"}


def migrate(path: Path) -> int:
    if not path.exists():
        print(f"No existe {path}. Nada que migrar.")
        return 0

    items = json.loads(path.read_text(encoding="utf-8") or "[]")
    if not isinstance(items, list):
        raise ValueError("El archivo no contiene una lista.")

    changed = 0
    for item in items:
        if not isinstance(item, dict):
            continue
        for old, new in RENAMES.items():
            if old in item and new not in item:
                item[new] = item.pop(old)
                changed += 1

    if changed:
        backup = path.with_suffix(path.suffix + ".bak")
        if not backup.exists():
            shutil.copy2(path, backup)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(path)

    return changed


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/knowledge.json")
    print(f"Claves renombradas: {migrate(target)}")
