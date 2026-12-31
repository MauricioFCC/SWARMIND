"""swarmind.py — Fachada CLI única del harness (subcomandos ortogonales).

Uso:
    python scripts/swarmind.py plan "<tarea>" [--json]
    python scripts/swarmind.py brief --spec S [--diff D] [--budget 4000]
    python scripts/swarmind.py evidence [--feature ID] [--out DIR]
    python scripts/swarmind.py audit [--paths P...] [--strict] [--json]
    python scripts/swarmind.py review --spec S --diff D
    python scripts/swarmind.py doctor
    python scripts/swarmind.py test <target>...

Exit: 0 ok, 1 fallo/hallazgos, 2 uso inválido.

Spec: docs/specs/swarmind-cli.md.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import logging
import os
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

from harness.context.repomap import build_repomap
from harness.quality.cli_contract import audit_paths as audit_clis
from harness.quality.cli_contract import render as render_clis
from harness.quality.context_brief import build_brief, render_brief
from harness.quality.feature_map import (
    default_feature_map,
    find_feature,
    load_feature_map,
    render_evidence,
    run_feature,
)
from harness.quality.playbooks import render_plan, select_playbook
from harness.quality.review_rules import render_findings
from harness.quality.review_rules import scan_paths as scan_reviews
from harness.quality.shell_compress import CompressedOutput, compress_output
from harness.quality.test_selector import parse_porcelain, select_tests
from harness.validation.blind_review import build_blind_packet, render_markdown

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable

#: Runner inyectable: (argv, cwd) -> (exit, salida, ms).
Runner = Callable[[Sequence[str], Path | None], tuple[int, str, int]]


def _default_runner(command: Sequence[str], cwd: Path | None) -> tuple[int, str, int]:
    """Ejecuta un comando y captura salida combinada.

    Args:
        command: argv.
        cwd: Directorio de trabajo.

    Returns:
        ``(exit, salida, duracion_ms)``.
    """
    started = time.perf_counter()
    env = dict(os.environ)
    if "--testmon" in command:
        env.setdefault("COVERAGE_CORE", "ctrace")
    result = subprocess.run(
        list(command),
        cwd=cwd or ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        env=env,
    )
    return (
        result.returncode,
        (result.stdout or "") + (result.stderr or ""),
        int((time.perf_counter() - started) * 1000),
    )


def cmd_plan(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Emite el plan de un playbook.

    Args:
        args: Argumentos (``task``, ``json``).
        runner: No usado (firma común).

    Returns:
        0.
    """
    playbook = select_playbook(args.task)
    if args.json:
        print(
            json.dumps(
                {
                    "playbook": playbook.id,
                    "stage": playbook.stage,
                    "steps": list(playbook.steps),
                    "evidence": list(playbook.evidence),
                    "principles": list(playbook.principles),
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print(render_plan(args.task, playbook))
    return 0


def cmd_brief(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Emite el contexto acotado de spec + diff.

    Args:
        args: Argumentos (``spec``, ``diff``, ``budget``, ``json``).
        runner: No usado.

    Returns:
        0, o 2 si no se puede leer la spec.
    """
    try:
        spec = Path(args.spec).read_text(encoding="utf-8")
        diff = Path(args.diff).read_text(encoding="utf-8") if args.diff else ""
    except OSError as exc:
        print(f"WHAT: no se pudo leer | WHY: {exc} | WHERE: brief")
        return 2
    brief = build_brief(spec, diff, max_chars=args.budget)
    print(json.dumps(brief.to_dict(), indent=2) if args.json else render_brief(brief))
    return 0


def cmd_evidence(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Ejecuta el mapa de features y emite evidencia.

    Args:
        args: Argumentos (``map``, ``feature``, ``out``).
        runner: Runner inyectable.

    Returns:
        0 si todo pasa, 1 si alguna feature falla, 2 uso inválido.
    """
    try:
        features = load_feature_map(args.map) if args.map else default_feature_map()
    except ValueError as exc:
        print(str(exc))
        return 2
    if args.feature:
        selected = find_feature(features, args.feature)
        if selected is None:
            print(f"WHAT: feature desconocida {args.feature!r} | WHERE: --feature")
            return 2
        features = (selected,)
    bundles = [run_feature(feature, runner=runner) for feature in features]
    markdown = render_evidence(bundles)
    if args.out:
        out_dir = Path(args.out)
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "evidence.md").write_text(markdown, encoding="utf-8")
    else:
        print(markdown)
    return 0 if all(bundle.ok for bundle in bundles) else 1


def cmd_audit(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Combina correcciones recurrentes y contrato de CLI.

    Args:
        args: Argumentos (``paths``, ``strict``, ``json``).
        runner: No usado.

    Returns:
        0 informativo, 1 strict con hallazgos.
    """
    reviews = scan_reviews(args.paths)
    clis = audit_clis(args.paths)
    if args.json:
        print(
            json.dumps(
                {
                    "review_rules": len(reviews),
                    "cli_contract": len(clis),
                    "errors": sum(1 for item in clis if item.severity.value == "error"),
                },
                indent=2,
            )
        )
    else:
        if reviews:
            print(render_findings(reviews))
        if clis:
            print(render_clis(clis))
        print(f"audit: review_rules={len(reviews)} cli_contract={len(clis)}")
    return 1 if args.strict and (reviews or clis) else 0


def cmd_review(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Genera el paquete de revisión ciega.

    Args:
        args: Argumentos (``spec``, ``diff``, ``max_diff_chars``).
        runner: No usado.

    Returns:
        0 aprobado, 1 bloqueado, 2 error de lectura.
    """
    try:
        spec = Path(args.spec).read_text(encoding="utf-8")
        diff = Path(args.diff).read_text(encoding="utf-8")
    except OSError as exc:
        print(f"WHAT: no se pudo leer | WHY: {exc} | WHERE: review")
        return 2
    packet = build_blind_packet(spec, diff, max_diff_chars=args.max_diff_chars)
    print(render_markdown(packet))
    return 0 if packet.approved_for_review else 1


def cmd_doctor(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Ejecuta los health-checks en un solo comando.

    Args:
        args: Argumentos (``json``).
        runner: Runner inyectable.

    Returns:
        0 si todo pasa, 1 si algún check falla.
    """
    run = runner or _default_runner
    checks = (
        ("verify", [PYTHON, "scripts/verify_swarmind_setup.py", "--quiet"]),
        ("wire", [PYTHON, "scripts/wire_agents.py", "--check"]),
        ("canary", [PYTHON, "scripts/canary.py", "--report"]),
    )
    results = []
    for name, command in checks:
        code, output, _ = run(command, ROOT)
        results.append({"check": name, "exit": code, "ok": code == 0, "out": output.strip()[:200]})
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for item in results:
            print(f"[{'OK' if item['ok'] else 'FAIL'}] {item['check']}: {item['out'] or 'sin salida'}")
    return 0 if all(item["ok"] for item in results) else 1


def _changed_targets(
    args: argparse.Namespace, run: Runner
) -> tuple[list[str] | None, int | None]:
    """Resuelve targets para ``test --changed``; ``(targets, exit|None)``."""
    code, output, _ = run(["git", "status", "--porcelain"], ROOT)
    if code != 0:
        return None, 2
    changed = parse_porcelain(output)
    selected = select_tests(ROOT, changed)
    if selected:
        print(f"# tests afectados: {len(selected)}")
        return selected, None
    harness_py = [p for p in changed if p.startswith("harness/") and p.endswith(".py")]
    if harness_py:
        print("# sin mapeo de tests; fallback a targets", file=sys.stderr)
        return list(args.targets), None
    print("# sin tests afectados")
    return None, 0


def _testmon_available() -> bool:
    """True si el plugin pytest-testmon esta instalado (modulo testmon)."""
    return importlib.util.find_spec("testmon") is not None


def cmd_test(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Ejecuta pytest (--changed/--testmon) y resume."""
    run = runner or _default_runner
    if args.testmon and args.changed:
        print(
            "WHAT: --testmon y --changed son excluyentes | WHY: dos selectores "
            "distintos | WHERE: swarmind test",
            file=sys.stderr,
        )
        return 2
    if args.testmon and not _testmon_available():
        print(
            "WHAT: pytest-testmon no instalado | WHY: --testmon requiere el "
            "plugin | WHERE: uv add --dev pytest-testmon",
            file=sys.stderr,
        )
        return 2
    targets = list(args.targets)
    if args.changed:
        selected, early = _changed_targets(args, run)
        if early is not None:
            return early
        targets = selected or []
    extra = ["--testmon"] if args.testmon else []
    command = [PYTHON, "-m", "pytest", *targets, *extra, "-q", "--tb=line"]
    code, output, ms = run(command, ROOT)
    tail = [line for line in output.splitlines() if line.strip()][-8:]
    print("\n".join(tail) or "(sin salida)")
    print(f"exit={code} ({ms} ms)")
    return code


def _stats_payload(result: CompressedOutput) -> dict[str, object]:
    """Serializa las metricas de compresion para ``run --json``."""
    return {
        "raw_chars": result.raw_chars,
        "out_chars": result.out_chars,
        "raw_lines": result.raw_lines,
        "out_lines": result.out_lines,
        "saved_pct": result.saved_pct,
        "estimated_tokens_before": result.estimated_tokens_before,
        "estimated_tokens_after": result.estimated_tokens_after,
        "truncated": result.truncated,
        "kind": result.kind,
    }


def cmd_run(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Ejecuta un comando y muestra su salida comprimida (exit passthrough)."""
    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    if not command:
        print(
            "WHAT: falta comando | WHY: run necesita un argv | WHERE: swarmind run",
            file=sys.stderr,
        )
        return 2
    run = runner or _default_runner
    code, output, ms = run(command, ROOT)
    result = compress_output(
        output, max_lines=args.max_lines, max_chars=args.max_chars
    )
    if args.json:
        payload = {
            "exit": code,
            "ms": ms,
            "output": result.text,
            "stats": _stats_payload(result),
        }
        print(json.dumps(payload, ensure_ascii=False))
    else:
        if result.text:
            print(result.text)
        print(
            f"[run] exit={code} raw={result.raw_chars} out={result.out_chars} "
            f"saved={result.saved_pct}% lines={result.raw_lines}->"
            f"{result.out_lines} tokens={result.estimated_tokens_before}->"
            f"{result.estimated_tokens_after} ms={ms}",
            file=sys.stderr,
        )
    return code


def cmd_map(args: argparse.Namespace, runner: Runner | None = None) -> int:
    """Genera el RepoMap acotado del repo (o --root)."""
    del runner
    root = Path(args.root)
    if not root.is_dir():
        print(
            f"WHAT: root invalido '{root}' | WHY: no existe directorio | "
            "WHERE: swarmind map",
            file=sys.stderr,
        )
        return 2
    repomap = build_repomap(
        root, budget_tokens=args.budget, include_tests=args.include_tests
    )
    stats = {
        "files": repomap.stats.files,
        "symbols": repomap.stats.symbols,
        "kept": repomap.stats.kept,
        "tokens": repomap.stats.tokens,
    }
    if args.json:
        print(json.dumps({"text": repomap.text, "stats": stats}, ensure_ascii=False))
    else:
        if repomap.text:
            print(repomap.text)
        print(
            f"# repomap files={stats['files']} symbols={stats['symbols']} "
            f"kept={stats['kept']} tokens={stats['tokens']}"
        )
    return 0


def _parser() -> argparse.ArgumentParser:
    """Construye el parser con subcomandos.

    Returns:
        Parser de argparse.
    """
    parser = argparse.ArgumentParser(description="Fachada CLI de SWARMIND")
    sub = parser.add_subparsers(dest="command", required=True)

    plan = sub.add_parser("plan", help="playbook y pasos")
    plan.add_argument("task")
    plan.add_argument("--json", action="store_true")
    plan.set_defaults(func=cmd_plan)

    brief = sub.add_parser("brief", help="contexto acotado")
    brief.add_argument("--spec", required=True)
    brief.add_argument("--diff", default="")
    brief.add_argument("--budget", type=int, default=4_000)
    brief.add_argument("--json", action="store_true")
    brief.set_defaults(func=cmd_brief)

    evidence = sub.add_parser("evidence", help="evidencia de features")
    evidence.add_argument("--map", default="")
    evidence.add_argument("--feature", default="")
    evidence.add_argument("--out", default="")
    evidence.set_defaults(func=cmd_evidence)

    audit = sub.add_parser("audit", help="checks y contrato de CLI")
    audit.add_argument("--paths", nargs="+", default=["harness", "scripts"])
    audit.add_argument("--strict", action="store_true")
    audit.add_argument("--json", action="store_true")
    audit.set_defaults(func=cmd_audit)

    review = sub.add_parser("review", help="paquete de revisión ciega")
    review.add_argument("--spec", required=True)
    review.add_argument("--diff", required=True)
    review.add_argument("--max-diff-chars", type=int, default=20_000)
    review.set_defaults(func=cmd_review)

    doctor = sub.add_parser("doctor", help="salud del harness")
    doctor.add_argument("--json", action="store_true")
    doctor.set_defaults(func=cmd_doctor)

    test = sub.add_parser("test", help="pytest compacto")
    test.add_argument("targets", nargs="*", default=["harness/tests"])
    test.add_argument(
        "--changed",
        action="store_true",
        help="selecciona solo tests afectados por git status (AST)",
    )
    test.add_argument(
        "--testmon",
        action="store_true",
        help="usa pytest-testmon (requiere plugin; fija COVERAGE_CORE=ctrace)",
    )
    test.set_defaults(func=cmd_test)

    run = sub.add_parser("run", help="ejecuta comando y comprime salida")
    run.add_argument("--max-lines", type=int, default=120)
    run.add_argument("--max-chars", type=int, default=12000)
    run.add_argument("--json", action="store_true")
    run.add_argument("command", nargs=argparse.REMAINDER)
    run.set_defaults(func=cmd_run)

    map_cmd = sub.add_parser("map", help="RepoMap con presupuesto de tokens")
    map_cmd.add_argument("--root", default=".")
    map_cmd.add_argument("--budget", type=int, default=1000)
    map_cmd.add_argument("--include-tests", action="store_true")
    map_cmd.add_argument("--json", action="store_true")
    map_cmd.set_defaults(func=cmd_map)
    return parser


def main(argv: Sequence[str] | None = None, runner: Runner | None = None) -> int:
    """Punto de entrada de la fachada.

    Args:
        argv: Argumentos (None usa ``sys.argv``).
        runner: Runner inyectable para doctor/test/evidence.

    Returns:
        Exit code del subcomando.
    """
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError) as exc:
        logger.debug(
            "swarmind: stdout no reconfigurable a utf-8 (%s); salida por defecto",
            exc,
        )
    args = _parser().parse_args(argv)
    return int(args.func(args, runner))


__all__ = ["main"]
if __name__ == "__main__":
    sys.exit(main())
