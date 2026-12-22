"""Carga de habilidades (SKILL.md) del agente.

Cada skill vive en ``skills/<nombre>/SKILL.md`` con un frontmatter muy simple:

    ---
    name: mi-skill
    description: Cuándo debe usarse esta skill.
    ---

    Instrucciones en Markdown...

El catálogo (nombre y descripción) se muestra al modelo en el prompt de
sistema. El contenido completo solo se lee cuando el modelo llama a la
herramienta ``load_skill``.
"""

import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

SKILLS_DIR = Path(__file__).resolve().parent / "skills"
SKILL_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _parse_skill_file(path: Path) -> dict | None:
    """Lee un SKILL.md y devuelve {name, description, body, path} o None."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError as exc:
        logger.warning("No se pudo leer %s: %s", path, exc)
        return None

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        logger.warning("Skill sin frontmatter: %s", path)
        return None

    closing_index = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            closing_index = index
            break
    if closing_index is None:
        logger.warning("Skill sin cierre de frontmatter: %s", path)
        return None

    metadata: dict[str, str] = {}
    for line in lines[1:closing_index]:
        if not line.strip() or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        metadata[key.strip().lower()] = value.strip().strip('"').strip("'")

    name = metadata.get("name", "").strip()
    description = metadata.get("description", "").strip()
    body = "\n".join(lines[closing_index + 1 :]).strip()

    if not SKILL_NAME_RE.match(name):
        logger.warning("Skill con nombre no válido (%s): %s", name, path)
        return None
    if not description or not body:
        logger.warning("Skill sin descripción o sin instrucciones: %s", path)
        return None

    return {
        "name": name,
        "description": description,
        "body": body,
        "path": str(path),
    }


def list_skills(skills_dir: Path | str | None = None) -> list[dict]:
    """Devuelve las skills válidas ordenadas por nombre."""
    directory = Path(skills_dir) if skills_dir is not None else SKILLS_DIR
    if not directory.is_dir():
        return []

    skills: dict[str, dict] = {}
    for path in sorted(directory.glob("*/SKILL.md")):
        skill = _parse_skill_file(path)
        if skill is None:
            continue
        if skill["name"] in skills:
            logger.warning("Skill duplicada ignorada: %s (%s)", skill["name"], path)
            continue
        skills[skill["name"]] = skill

    return [skills[name] for name in sorted(skills)]


def format_skills_catalog(skills_dir: Path | str | None = None) -> str:
    """Devuelve las líneas nombre + descripción que ve el modelo."""
    return "\n".join(
        f"- {skill['name']}: {skill['description']}"
        for skill in list_skills(skills_dir)
    )


def load_skill_content(name: str, skills_dir: Path | str | None = None) -> str:
    """Devuelve las instrucciones completas de una skill o un texto de error."""
    if not isinstance(name, str) or not name.strip():
        return "Error: falta el nombre de la habilidad."
    wanted = name.strip()
    skills = list_skills(skills_dir)
    for skill in skills:
        if skill["name"] == wanted:
            return skill["body"]
    available = ", ".join(skill["name"] for skill in skills) or "ninguna"
    return f"Error: no existe la habilidad '{wanted}'. Disponibles: {available}."
