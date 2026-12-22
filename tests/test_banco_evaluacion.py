"""Pruebas de las utilidades del banco de evaluación (sin llamar a Groq)."""

import json

from evaluacion import ejecutar_banco as banco


def test_normalize_quita_acentos_y_mayusculas() -> None:
    assert banco.normalize("¿Cuál es mi PROYECTO?") == "¿cual es mi proyecto?"


def test_parse_responses_separa_turnos_y_conserva_multilinea() -> None:
    stdout = (
        "Agente listo. Escribe 'salir' para terminar.\n"
        "Tú: Agente: Primera respuesta\n"
        "Tú: Agente: Segunda línea 1\nlínea 2\n"
        "Tú: \n"
    )

    assert banco.parse_responses(stdout) == ["Primera respuesta", "Segunda línea 1\nlínea 2"]


def test_parse_trace_lee_intencion_y_herramientas() -> None:
    stderr = "\n".join(
        [
            "INFO httpx2: HTTP Request: POST https://api.groq.com/...",
            "DEBUG agent: Intención de memoria: {'status': 'ok', 'categories': ['proyecto']}",
            "DEBUG agent: Conocimientos recuperados: 1",
            "INFO agent: Ejecutando herramienta calculate",
            "INFO agent: Herramienta search_web reutilizada de la caché",
            "DEBUG agent: Intención de memoria: {'status': 'none', 'categories': []}",
        ]
    )

    trace = banco.parse_trace(stderr)

    assert len(trace) == 2
    assert trace[0]["intent"] == {"status": "ok", "categories": ["proyecto"]}
    assert trace[0]["tools"] == ["calculate", "search_web"]
    assert trace[1]["intent"] == {"status": "none", "categories": []}
    assert trace[1]["tools"] == []


def test_evaluate_case_aprueba_cuando_todo_coincide() -> None:
    case = {
        "pregunta": "¿Cuál es mi proyecto?",
        "categorias": ["proyecto"],
        "debe_contener": ["agente", "python"],
        "debe_contener_alguno": ["breve", "concis"],
        "no_debe_contener": ["groq"],
    }
    segment = {"intent": {"status": "ok", "categories": ["proyecto"]}, "tools": []}

    checks = banco.evaluate_case(
        case, "Tu proyecto es un agente en Python, con respuestas concisas.", segment
    )

    assert all(item["ok"] for item in checks)


def test_load_failed_ids_lee_solo_los_fallos(tmp_path) -> None:
    report = tmp_path / "resultado.json"
    report.write_text(
        json.dumps(
            {
                "casos": [
                    {"id": "M01", "estado": "OK"},
                    {"id": "M06", "estado": "FALLA"},
                    {"id": "M09", "estado": "FALLA"},
                ]
            }
        ),
        encoding="utf-8",
    )

    assert banco.load_failed_ids(report) == ["M06", "M09"]


def test_add_required_cases_incluye_dependencias_en_orden() -> None:
    all_cases = [
        {"id": "A01", "grupo": "aprendizaje"},
        {"id": "A02", "grupo": "aprendizaje", "requiere": ["A01"]},
        {"id": "M01", "grupo": "memoria"},
    ]

    selected = [all_cases[1]]

    assert [case["id"] for case in banco.add_required_cases(selected, all_cases)] == [
        "A01",
        "A02",
    ]


def test_evaluate_case_comprueba_conocimiento_aprendido() -> None:
    case = {
        "pregunta": "x",
        "aprende": {"categoria": "tecnologia", "contiene": "rust"},
    }

    ok_checks = banco.evaluate_case(
        case,
        "ok",
        None,
        [{"category": "tecnologia", "content": "Aprende a programar en Rust"}],
    )
    bad_checks = banco.evaluate_case(
        case,
        "ok",
        None,
        [{"category": "objetivo", "content": "Aprende Rust"}],
    )

    assert any(item["check"] == "aprende" and item["ok"] for item in ok_checks)
    assert any(item["check"] == "aprende" and not item["ok"] for item in bad_checks)


def test_evaluate_case_detecta_categorias_herramientas_y_respuesta_vacia() -> None:
    case = {"pregunta": "x", "categorias": ["tecnologia"], "herramientas": ["calculate"]}
    segment = {"intent": {"status": "none", "categories": []}, "tools": []}

    checks = banco.evaluate_case(case, "", segment)

    failed = {item["check"] for item in checks if not item["ok"]}
    assert {"respuesta_no_vacia", "categorias", "herramientas"} <= failed
