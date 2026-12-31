"""canary.py — CLI de canary de prompts/skills.

Uso:
    python scripts/canary.py --samples 200 --failures 0 --max-fail-rate 0.05
    python scripts/canary.py --bucket <sesion> --percent 10
    python scripts/canary.py --variant pstack --stage 5 --record success
    python scripts/canary.py --variant pstack --status --max-fail-rate 0.03
    python scripts/canary.py --report

Exit: 0 promote/registro, 1 rollback, 3 hold, 2 uso inválido.

Spec: docs/specs/canary-rollout.md.
"""

from __future__ import annotations

import argparse
import json
import sys

from harness.quality.canary import (
    DEFAULT_MIN_SAMPLES,
    CanaryReport,
    Verdict,
    assign,
    bucket,
    evaluate_plan,
    evaluate_stage,
)
from harness.quality.canary_store import DEFAULT_STAGES, CanaryStore

_EXIT = {Verdict.PROMOTE: 0, Verdict.ROLLBACK: 1, Verdict.HOLD: 3}


def _stages(raw: str) -> tuple[int, ...]:
    """Parsea una lista ``5,20,50,100`` de etapas.

    Args:
        raw: Texto separado por comas.

    Returns:
        Tupla de etapas.

    Raises:
        ValueError: Si algún valor no es un entero 1..100.
    """
    values = tuple(int(part) for part in raw.split(",") if part.strip())
    if not values or any(not 1 <= value <= 100 for value in values):
        raise ValueError("WHAT: etapas invalidas | WHERE: --stages")
    return values


def _report(report: CanaryReport, as_json: bool) -> None:
    """Imprime un ``CanaryReport``.

    Args:
        report: Resultado a imprimir.
        as_json: Si True, salida JSON.
    """
    if as_json:
        print(
            json.dumps(
                {
                    "decision": report.decision.value,
                    "next_percent": report.next_percent,
                    "stages": [
                        {
                            "stage": item.stage,
                            "samples": item.samples,
                            "failures": item.failures,
                            "lower": round(item.lower, 4),
                            "upper": round(item.upper, 4),
                            "verdict": item.verdict.value,
                        }
                        for item in report.evaluations
                    ],
                },
                indent=2,
            )
        )
        return
    print(f"decision={report.decision.value} next={report.next_percent}%")
    for item in report.evaluations:
        print(
            f"  stage={item.stage}% samples={item.samples} failures={item.failures} "
            f"lower={item.lower:.4f} upper={item.upper:.4f} -> {item.verdict.value}"
        )


def _status(args: argparse.Namespace) -> int:
    """Evalúa el plan de una variante desde el almacén.

    Args:
        args: Argumentos parseados.

    Returns:
        Exit code del veredicto.
    """
    store = CanaryStore(args.store)
    counts = store.all_counts(args.variant)
    outcomes = {stage: (item.samples, item.failures) for stage, item in counts.items()}
    criticals = {stage: item.criticals for stage, item in counts.items()}
    report = evaluate_plan(
        _stages(args.stages),
        outcomes,
        args.max_fail_rate,
        args.min_samples,
        criticals,
    )
    _report(report, args.json)
    return _EXIT[report.decision]


def _record(args: argparse.Namespace) -> int:
    """Registra un outcome de la variante.

    Args:
        args: Argumentos parseados.

    Returns:
        0 si se registró; 2 si el outcome es desconocido.
    """
    mapping = {"success": True, "failure": False, "critical": False}
    if args.record not in mapping:
        print("WHAT: --record invalido | WHY: usa success|failure|critical | WHERE: CLI")
        return 2
    store = CanaryStore(args.store)
    outcome = store.record(
        args.variant,
        args.stage,
        mapping[args.record],
        critical=args.record == "critical",
    )
    print(
        f"recorded variant={outcome.variant} stage={outcome.stage} "
        f"success={outcome.success} critical={outcome.critical}"
    )
    return 0


def _report_all(args: argparse.Namespace) -> int:
    """Resume todas las variantes registradas (advisory, nunca falla).

    Args:
        args: Argumentos parseados.

    Returns:
        0 siempre (sin datos también es 0).
    """
    store = CanaryStore(args.store)
    variants = store.variants()
    if not variants:
        print("canary: sin datos registrados")
        return 0
    for variant in variants:
        counts = store.all_counts(variant)
        failures = sum(item.failures for item in counts.values())
        samples = sum(item.samples for item in counts.values())
        print(f"{variant}: samples={samples} failures={failures} stages={sorted(counts)}")
    return 0


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 promote/registro, 1 rollback, 3 hold, 2 uso inválido.
    """
    parser = argparse.ArgumentParser(description="Canary de prompts/skills")
    parser.add_argument("--samples", type=int, default=None)
    parser.add_argument("--failures", type=int, default=0)
    parser.add_argument("--max-fail-rate", type=float, default=None)
    parser.add_argument("--min-samples", type=int, default=DEFAULT_MIN_SAMPLES)
    parser.add_argument("--critical", type=int, default=0)
    parser.add_argument("--bucket", default="", help="Mostrar cohorte de una sesión")
    parser.add_argument("--percent", type=int, default=10)
    parser.add_argument("--salt", default="")
    parser.add_argument("--variant", default="", help="Variante evaluada/registrada")
    parser.add_argument("--stage", type=int, default=5, help="Exposición (1..100)")
    parser.add_argument("--record", default="", help="success|failure|critical")
    parser.add_argument("--status", action="store_true", help="Evaluar variante del store")
    parser.add_argument("--report", action="store_true", help="Resumen de variantes")
    parser.add_argument("--stages", default=",".join(map(str, DEFAULT_STAGES)))
    parser.add_argument("--store", default=None, help="Ruta del JSONL de outcomes")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.bucket:
        print(1 if assign(args.bucket, args.percent, args.salt) else 0)
        return 0
    if args.record:
        return _record(args)
    if args.status:
        if not args.variant or args.max_fail_rate is None:
            print("WHAT: faltan --variant/--max-fail-rate | WHERE: --status")
            return 2
        return _status(args)
    if args.report:
        return _report_all(args)

    if args.samples is None or args.max_fail_rate is None:
        print("WHAT: faltan --samples/--max-fail-rate | WHY: no hay evidencia que evaluar | WHERE: canary.py")
        return 2
    try:
        result = evaluate_stage(
            args.samples,
            args.failures,
            args.max_fail_rate,
            args.min_samples,
            args.critical,
        )
    except ValueError as exc:
        print(str(exc))
        return 2

    if args.json:
        print(
            json.dumps(
                {
                    "verdict": result.verdict.value,
                    "samples": result.samples,
                    "failures": result.failures,
                    "lower": round(result.lower, 4),
                    "upper": round(result.upper, 4),
                    "bucket_sample": bucket("demo", args.salt),
                },
                indent=2,
            )
        )
    else:
        print(
            f"verdict={result.verdict.value} samples={result.samples} "
            f"failures={result.failures} lower={result.lower:.4f} "
            f"upper={result.upper:.4f}"
        )
    return _EXIT[result.verdict]


if __name__ == "__main__":
    sys.exit(main())
