"""canary.py — CLI de canary de prompts/skills.

Uso:
    python scripts/canary.py --samples 200 --failures 0 --max-fail-rate 0.05
    python scripts/canary.py --samples 100 --failures 5 --max-fail-rate 0.03 --json
    python scripts/canary.py --bucket <sesion> --percent 10

Exit: 0 promote, 1 rollback, 3 hold, 2 uso inválido.

Spec: docs/specs/canary-rollout.md.
"""

from __future__ import annotations

import argparse
import json
import sys

from harness.quality.canary import (
    DEFAULT_MIN_SAMPLES,
    Verdict,
    assign,
    bucket,
    evaluate_stage,
)

_EXIT = {Verdict.PROMOTE: 0, Verdict.ROLLBACK: 1, Verdict.HOLD: 3}


def main() -> int:
    """Punto de entrada de la CLI.

    Returns:
        0 promote, 1 rollback, 3 hold, 2 uso inválido.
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
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    if args.bucket:
        print(1 if assign(args.bucket, args.percent, args.salt) else 0)
        return 0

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
