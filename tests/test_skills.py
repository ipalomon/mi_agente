"""Pruebas del cargador de habilidades (SKILL.md) y de la herramienta load_skill."""

from pathlib import Path

import agent as agent_mod
from agent import Agent, _build_system_prompt
from skills import format_skills_catalog, list_skills, load_skill_content
from tools import OPENAI_TOOLS, TOOLS, execute_tool


def _write_skill(root: Path, folder: str, name: str, description: str, body: str) -> None:
    path = root / folder / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\nname: {name}\ndescription: {description}\n---\n\n{body}\n",
        encoding="utf-8",
    )


def test_list_skills_lee_frontmatter_y_ordena_por_nombre(tmp_path) -> None:
    _write_skill(tmp_path, "zeta", "zeta-skill", "Descripcion Z", "Haz Z.")
    _write_skill(tmp_path, "alfa", "alfa-skill", '"Descripcion A"', "Haz A.")

    skills = list_skills(tmp_path)

    assert [skill["name"] for skill in skills] == ["alfa-skill", "zeta-skill"]
    assert skills[0]["description"] == "Descripcion A"
    assert "Haz A." in skills[0]["body"]


def test_list_skills_ignora_archivos_invalidos(tmp_path) -> None:
    _write_skill(tmp_path, "valida", "valida", "Descripcion valida", "Haz algo.")
    _write_skill(tmp_path, "mayusculas", "NO-VALIDA", "Descripcion", "Haz algo.")
    _write_skill(tmp_path, "sin-descripcion", "sin-descripcion", "", "Haz algo.")
    sin_frontmatter = tmp_path / "rota" / "SKILL.md"
    sin_frontmatter.parent.mkdir(parents=True)
    sin_frontmatter.write_text("# sin frontmatter\n", encoding="utf-8")

    skills = list_skills(tmp_path)

    assert [skill["name"] for skill in skills] == ["valida"]


def test_format_skills_catalog_lista_nombre_y_descripcion(tmp_path) -> None:
    _write_skill(tmp_path, "uno", "uno", "Hace una cosa", "Instrucciones de uno.")

    catalog = format_skills_catalog(tmp_path)

    assert catalog == "- uno: Hace una cosa"


def test_load_skill_content_devuelve_cuerpo_y_rechaza_desconocidas(tmp_path) -> None:
    _write_skill(tmp_path, "uno", "uno", "Hace una cosa", "Instrucciones de uno.")

    assert load_skill_content("uno", tmp_path) == "Instrucciones de uno."
    error = load_skill_content("../secreto", tmp_path)
    assert error.startswith("Error: no existe la habilidad")
    assert "uno" in error


def test_load_skill_esta_registrada_como_herramienta() -> None:
    assert "load_skill" in TOOLS
    assert any(tool["function"]["name"] == "load_skill" for tool in OPENAI_TOOLS)


def test_execute_tool_load_skill_lee_las_skills_del_proyecto() -> None:
    result = execute_tool("load_skill", {"name": "explicaciones-paso-a-paso"})

    assert "Explicaciones paso a paso" in result
    assert "pasos numerados" in result


def test_execute_tool_load_skill_desconocida_devuelve_error() -> None:
    result = execute_tool("load_skill", {"name": "no-existe"})

    assert result.startswith("Error: no existe la habilidad")


def test_system_prompt_incluye_catalogo_y_orden(tmp_path) -> None:
    prompt = _build_system_prompt()

    assert "HABILIDADES (SKILLS) DISPONIBLES" in prompt
    assert "explicaciones-paso-a-paso" in prompt
    assert "revision-codigo" in prompt
    assert "load_skill" in prompt


def test_agent_usa_el_prompt_con_skills(monkeypatch) -> None:
    class _DummyClient:
        def __init__(self, **kwargs) -> None:
            self.kwargs = kwargs

    class _DummyMemory:
        def __init__(self, *args, **kwargs) -> None:
            pass

    monkeypatch.setattr(agent_mod, "OpenAI", _DummyClient)
    monkeypatch.setattr(agent_mod, "Memory", _DummyMemory)
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo-de-prueba")

    agent = Agent()

    assert "HABILIDADES (SKILLS) DISPONIBLES" in agent.messages[0]["content"]
    assert "explicaciones-paso-a-paso" in agent.messages[0]["content"]
