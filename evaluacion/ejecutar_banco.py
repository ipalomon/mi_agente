#!/usr/bin/env python3
"""Ejecuta el banco de pruebas de extremo a extremo contra ``python main.py``.

Uso (desde la raíz del proyecto):
    python evaluacion/ejecutar_banco.py
    python evaluacion/ejecutar_banco.py --grupo memoria --limite 3
    python evaluacion/ejecutar_banco.py --ids M01,G02,T01

El script:
1. Copia la semilla de conocimientos a un directorio temporal ``data/``.
2. Arranca ``main.py`` una sola vez con todas las preguntas por la entrada
   estándar y ``LOG_LEVEL=DEBUG`` para poder leer la intención y las tools.
3. Compara la traza y las respuestas con las expectativas del banco.
4. Muestra un resumen y guarda el detalle en ``evaluacion/resultados/``.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from datetime import datetime
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
ROOT_DIR = EVAL_DIR.parent
DEFAULT_BANK = EVAL_DIR / "banco_preguntas.json"
RESULTS_DIR = EVAL_DIR / "resultados"

TURN_RE = re.compile(r"^Tú: Agente: (.*?)(?=^Tú: |\Z)", re.MULTILINE | re.DOTALL)
INTENT_RE = re.compile(r"Intención de memoria: (\{.*\})")
TOOL_RE = re.compile(r"(?:Ejecutando herramienta|Herramienta) ([A-Za-z_][A-Za-z0-9_]*)")


def normalize(text: str) -> str:
    """Pasa a minúsculas y quita acentos para comparar texto."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return without_marks.casefold()


def read_env_file(path: Path) -> dict[str, str]:
    """Lee un .env sencillo (CLAVE=valor) sin depender de python-dotenv."""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def build_env() -> dict[str, str]:
    env = os.environ.copy()
    for key, value in read_env_file(ROOT_DIR / ".env").items():
        if value and not env.get(key):
            env[key] = value
    # Una sola línea por pregunta y salida sin problemas de acentos en Windows.
    env["LOG_LEVEL"] = "DEBUG"
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def project_python() -> str:
    """Usa el Python del entorno virtual del proyecto si existe."""
    candidates = (
        ROOT_DIR / ".venv" / "Scripts" / "python.exe",
        ROOT_DIR / ".venv" / "bin" / "python",
    )
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return sys.executable


def load_failed_ids(report_path: Path) -> list[str]:
    """Devuelve los IDs con estado distinto de OK en un informe JSON."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    cases = report.get("casos", [])
    if not isinstance(cases, list):
        return []
    return [
        case["id"]
        for case in cases
        if isinstance(case, dict) and case.get("estado") != "OK" and "id" in case
    ]


def add_required_cases(selected: list[dict], all_cases: list[dict]) -> list[dict]:
    """Anade los casos requeridos por dependencias, en orden del banco."""
    by_id = {case["id"]: case for case in all_cases}
    selected_ids = {case["id"] for case in selected}
    pending = list(selected_ids)
    while pending:
        case_id = pending.pop()
        for required in by_id.get(case_id, {}).get("requiere", []):
            if required in by_id and required not in selected_ids:
                selected_ids.add(required)
                pending.append(required)
    return [case for case in all_cases if case["id"] in selected_ids]


def parse_responses(stdout: str) -> list[str]:
    return [match.group(1).strip() for match in TURN_RE.finditer(stdout)]


def parse_trace(stderr: str) -> list[dict]:
    segments: list[dict] = []
    for raw_line in stderr.splitlines():
        line = raw_line.strip()
        if "agent:" not in line:
            continue
        intent_match = INTENT_RE.search(line)
        if intent_match:
            try:
                intent = ast.literal_eval(intent_match.group(1))
            except (SyntaxError, ValueError):
                intent = None
            segments.append({"intent": intent, "tools": []})
            continue
        tool_match = TOOL_RE.search(line)
        if tool_match:
            if not segments:
                segments.append({"intent": None, "tools": []})
            segments[-1]["tools"].append(tool_match.group(1))
    return segments


def add_check(checks: list[dict], name: str, ok: bool, detail: str = "") -> None:
    checks.append({"check": name, "ok": bool(ok), "detalle": detail})


def evaluate_case(
    case: dict,
    response: str,
    segment: dict | None,
    knowledge_items: list[dict] | None = None,
) -> list[dict]:
    checks: list[dict] = []
    response_normalized = normalize(response)

    add_check(checks, "respuesta_no_vacia", bool(response.strip()), f"{len(response)} caracteres")

    intent = segment.get("intent") if segment else None
    tools = (segment or {}).get("tools", [])

    if "categorias" in case:
        expected_categories = sorted(case["categorias"])
        expected_status = "ok" if expected_categories else "none"
        if not isinstance(intent, dict):
            add_check(checks, "categorias", False, "no se encontro la traza de intencion en stderr")
        else:
            found_categories = sorted(intent.get("categories", []))
            status = intent.get("status")
            ok = found_categories == expected_categories and status == expected_status
            add_check(
                checks,
                "categorias",
                ok,
                f"esperado {expected_categories}/{expected_status}; "
                f"obtenido {found_categories}/{status}",
            )

    if "herramientas" in case:
        required = sorted(case["herramientas"])
        missing = [name for name in required if name not in tools]
        add_check(
            checks,
            "herramientas",
            not missing,
            f"requeridas {required}; usadas {sorted(set(tools))}",
        )

    for needle in case.get("debe_contener", []):
        ok = normalize(needle) in response_normalized
        add_check(checks, f"contiene:{needle}", ok)

    if "debe_contener_alguno" in case:
        options = case["debe_contener_alguno"]
        ok = any(normalize(option) in response_normalized for option in options)
        add_check(checks, "contiene_alguno", ok, " | ".join(options))

    for needle in case.get("no_debe_contener", []):
        ok = normalize(needle) not in response_normalized
        add_check(checks, f"no_contiene:{needle}", ok)

    if "aprende" in case:
        expected = case["aprende"]
        category = expected["categoria"]
        needle = expected["contiene"]
        if knowledge_items is None:
            add_check(checks, "aprende", False, "no se pudo leer knowledge.json")
        else:
            found = any(
                isinstance(item, dict)
                and item.get("category") == category
                and normalize(needle) in normalize(str(item.get("content", "")))
                for item in knowledge_items
            )
            add_check(checks, "aprende", found, f"{category}:{needle}")

    return checks


def render_markdown(result: dict) -> str:
    lines = [
        "# Resultado del banco de pruebas",
        "",
        f"- Fecha: {result['fecha']}",
        f"- Duracion: {result['duracion_segundos']:.1f} s",
        f"- Casos: {result['resumen']['total']} | OK: {result['resumen']['ok']} | "
        f"Falla: {result['resumen']['falla']} ({result['resumen']['porcentaje']:.1f} %)",
        f"- Precision de categorias: {result['resumen']['categorias_ok']}/"
        f"{result['resumen']['categorias_total']}",
        "",
        "| ID | Grupo | Pregunta | Estado | Fallos |",
        "| --- | --- | --- | --- | --- |",
    ]
    for case in result["casos"]:
        failed = ", ".join(
            f"{item['check']} ({item['detalle']})" if item["detalle"] else item["check"]
            for item in case["checks"]
            if not item["ok"]
        )
        question = case["pregunta"].replace("|", "\\|")
        state = "OK" if case["estado"] == "OK" else "FALLA"
        lines.append(f"| {case['id']} | {case['grupo']} | {question} | {state} | {failed} |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Banco de pruebas de extremo a extremo.")
    parser.add_argument("--banco", type=Path, default=DEFAULT_BANK)
    parser.add_argument("--grupo", action="append", dest="grupos")
    parser.add_argument("--ids", help="IDs separados por comas, por ejemplo M01,G02")
    parser.add_argument(
        "--solo-fallos",
        nargs="?",
        const="latest",
        metavar="INFORME",
        help=(
            "Ejecuta solo los casos con estado FALLA del informe indicado; "
            "sin ruta usa el ultimo de evaluacion/resultados/"
        ),
    )
    parser.add_argument("--limite", type=int, default=0)
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--pausa", type=float, default=0.0, help="Segundos entre preguntas")
    parser.add_argument("--sin-guardar", action="store_true")
    args = parser.parse_args()

    bank = json.loads(args.banco.read_text(encoding="utf-8"))
    all_cases = bank["casos"]
    cases = list(all_cases)

    if args.ids:
        wanted = {item.strip().upper() for item in args.ids.split(",") if item.strip()}
        cases = [case for case in cases if case["id"].upper() in wanted]
    if args.grupos:
        wanted_groups = {group.lower() for group in args.grupos}
        cases = [case for case in cases if case["grupo"].lower() in wanted_groups]
    if args.solo_fallos:
        if args.solo_fallos == "latest":
            reports = sorted(RESULTS_DIR.glob("resultado_*.json"))
            if not reports:
                print(
                    f"No hay informes en {RESULTS_DIR}; indica una ruta "
                    "o ejecuta primero el banco completo."
                )
                return 2
            report_path = reports[-1]
        else:
            report_path = Path(args.solo_fallos)
        if not report_path.exists():
            print(f"No existe el informe {report_path}.")
            return 2
        failed_ids = {case_id.upper() for case_id in load_failed_ids(report_path)}
        if not failed_ids:
            print(f"El informe {report_path} no tiene fallos.")
            return 0
        cases = [case for case in cases if case["id"].upper() in failed_ids]
        print(f"Fallos tomados de {report_path}: {', '.join(sorted(failed_ids))}")
    if args.limite > 0:
        cases = cases[: args.limite]

    selected_ids = {case["id"] for case in cases}
    cases = add_required_cases(cases, all_cases)
    added_ids = [case["id"] for case in cases if case["id"] not in selected_ids]
    if added_ids:
        print(f"Se anaden casos requeridos por dependencia: {', '.join(added_ids)}")

    if not cases:
        print("No hay casos que ejecutar con esos filtros.")
        return 2

    env = build_env()
    if not env.get("LLM_API_KEY"):
        print("Falta LLM_API_KEY en el entorno ni en .env; no se puede ejecutar el banco.")
        return 2

    seed_path = (args.banco.parent / bank["semilla"]).resolve()
    if not seed_path.exists():
        print(f"No existe la semilla {seed_path}")
        return 2

    print(f"Banco: {args.banco} ({len(cases)} de {len(all_cases)} casos)")
    print("Ejecutando main.py en una sesion aislada; puede tardar varios minutos...")

    with tempfile.TemporaryDirectory(prefix="mi_agente_banco_") as tmp:
        tmp_dir = Path(tmp)
        data_dir = tmp_dir / "data"
        data_dir.mkdir()
        shutil.copyfile(seed_path, data_dir / "knowledge.json")

        stdout_path = tmp_dir / "stdout.log"
        stderr_path = tmp_dir / "stderr.log"
        started = time.monotonic()
        timed_out = False
        timed_out_case = ""
        answered = 0

        with stdout_path.open("w", encoding="utf-8") as stdout_file, stderr_path.open(
            "w", encoding="utf-8"
        ) as stderr_file:
            process = subprocess.Popen(
                [project_python(), str(ROOT_DIR / "main.py")],
                cwd=tmp_dir,
                stdin=subprocess.PIPE,
                stdout=stdout_file,
                stderr=stderr_file,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=env,
            )
            assert process.stdin is not None
            stdin = process.stdin
            try:
                for index, case in enumerate(cases, start=1):
                    if process.poll() is not None:
                        break
                    stdin.write(case["pregunta"] + "\n")
                    stdin.flush()
                    while True:
                        if process.poll() is not None:
                            break
                        partial = stdout_path.read_text(encoding="utf-8", errors="replace")
                        answered = len(parse_responses(partial))
                        if answered >= index:
                            print(
                                f"  [{index}/{len(cases)}] {case['id']} respondido "
                                f"({time.monotonic() - started:.0f} s)",
                                flush=True,
                            )
                            break
                        if time.monotonic() - started > args.timeout:
                            timed_out = True
                            timed_out_case = case["id"]
                            break
                        time.sleep(0.3)
                    if timed_out or process.poll() is not None:
                        break
                    if args.pausa > 0:
                        time.sleep(args.pausa)
                if process.poll() is None and not timed_out:
                    stdin.write("salir\n")
                    stdin.flush()
                if not stdin.closed:
                    stdin.close()
                if not timed_out:
                    try:
                        process.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        timed_out = True
                        timed_out_case = "cierre"
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
        elapsed = time.monotonic() - started
        stdout_text = stdout_path.read_text(encoding="utf-8", errors="replace")
        stderr_text = stderr_path.read_text(encoding="utf-8", errors="replace")

        knowledge_items: list[dict] = []
        knowledge_path = data_dir / "knowledge.json"
        if knowledge_path.exists():
            try:
                loaded_knowledge = json.loads(knowledge_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                loaded_knowledge = []
            if isinstance(loaded_knowledge, list):
                knowledge_items = [item for item in loaded_knowledge if isinstance(item, dict)]

    if timed_out:
        print(
            f"Tiempo agotado ({args.timeout} s). Caso en curso: {timed_out_case}. "
            f"Respuestas completadas: {answered}/{len(cases)}."
        )
        agent_lines = [line for line in stderr_text.splitlines() if "agent:" in line]
        for line in agent_lines[-6:]:
            print("  ", line)
        return 1

    if process.returncode != 0:
        print(f"main.py termino con codigo {process.returncode}.")
        print(stderr_text[-1500:])
        return 1

    responses = parse_responses(stdout_text)
    trace = parse_trace(stderr_text)

    if len(responses) != len(cases):
        print(f"Aviso: se esperaban {len(cases)} respuestas y se leyeron {len(responses)}.")
    if len(trace) != len(cases):
        print(f"Aviso: se esperaban {len(cases)} trazas de intencion y se leyeron {len(trace)}.")

    results: list[dict] = []
    for index, case in enumerate(cases):
        response = responses[index] if index < len(responses) else ""
        segment = trace[index] if index < len(trace) else None
        checks = evaluate_case(case, response, segment, knowledge_items)
        intent = (segment or {}).get("intent") or {}
        results.append(
            {
                "id": case["id"],
                "grupo": case["grupo"],
                "pregunta": case["pregunta"],
                "estado": "OK" if all(item["ok"] for item in checks) else "FALLA",
                "respuesta": response,
                "categorias_esperadas": case.get("categorias"),
                "aprende_esperado": case.get("aprende"),
                "categorias_detectadas": intent.get("categories"),
                "estado_intencion": intent.get("status"),
                "herramientas_esperadas": case.get("herramientas"),
                "herramientas_usadas": (segment or {}).get("tools", []),
                "checks": checks,
            }
        )

    total = len(results)
    ok_count = sum(1 for item in results if item["estado"] == "OK")
    with_categories = [item for item in results if item["categorias_esperadas"] is not None]
    categories_ok = sum(
        1
        for item in with_categories
        if any(
            check_item["check"] == "categorias" and check_item["ok"]
            for check_item in item["checks"]
        )
    )

    groups: dict[str, dict[str, int]] = {}
    for case in results:
        bucket = groups.setdefault(case["grupo"], {"total": 0, "ok": 0})
        bucket["total"] += 1
        if case["estado"] == "OK":
            bucket["ok"] += 1

    learned_summary = [
        {"category": item.get("category"), "content": item.get("content")}
        for item in knowledge_items
    ]

    result = {
        "fecha": datetime.now().astimezone().isoformat(timespec="seconds"),
        "banco": str(args.banco),
        "semilla": str(seed_path),
        "duracion_segundos": elapsed,
        "resumen": {
            "total": total,
            "ok": ok_count,
            "falla": total - ok_count,
            "porcentaje": (100.0 * ok_count / total) if total else 0.0,
            "categorias_ok": categories_ok,
            "categorias_total": len(with_categories),
            "grupos": groups,
        },
        "casos": results,
        "conocimientos_finales": learned_summary,
    }

    print()
    print(
        f"RESULTADO: {ok_count}/{total} ({result['resumen']['porcentaje']:.1f} %) | "
        f"categorias {categories_ok}/{len(with_categories)}"
    )
    for group_name, bucket in groups.items():
        print(f"  {group_name:<12} {bucket['ok']}/{bucket['total']}")

    failed = [item for item in results if item["estado"] != "OK"]
    if failed:
        print("\nFallos:")
        for item in failed:
            reasons = [
                f"{check_item['check']}"
                + (f" [{check_item['detalle']}]" if check_item["detalle"] else "")
                for check_item in item["checks"]
                if not check_item["ok"]
            ]
            print(f"  - {item['id']} ({item['grupo']}): {'; '.join(reasons)}")
            print(f"      respuesta: {item['respuesta'][:160]!r}")

    if not args.sin_guardar:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        json_path = RESULTS_DIR / f"resultado_{stamp}.json"
        md_path = RESULTS_DIR / f"resultado_{stamp}.md"
        json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(render_markdown(result), encoding="utf-8")
        print(f"\nDetalle guardado en: {json_path}")
        print(f"Informe legible en:  {md_path}")

    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
