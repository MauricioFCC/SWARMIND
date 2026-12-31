"""
PBT Validation Stage — Property-Based Testing for LLM-generated code (ADR-0041 H3).

Integra Hypothesis-style property-based testing como stage posterior a la generación
de código por agentes Swarmind. El objetivo es validar invariantes semanticas
y detectar regresiones invisibles a tests unitarios tradicionales.

Flujo (oraculo mecanico, nunca un LLM juzgando a otro):
  1. Agent genera código (fuente Python).
  2. PBT stage extrae invariantes de docstrings + firma (AST).
  3. Genera @given strategies (Hypothesis) dirigidas por anotaciones.
  4. Ejecuta las hypotheses REALMENTE en subprocess aislado (hypothesis 6.x).
  5. Reporta: pass/fail, bugs descubiertos, invariantes rotas.

Seguridad (SEG): NUNCA se usa exec()/eval() en el proceso principal; cada
hypothesis se ejecuta en subprocess desde archivo temporal (tempfile), nunca
/tmp hardcodeado (ADR-0035 paths portables).

Inspirado en:
  - PBT‑Bench (arXiv 2605.15229, 2026‑05‑13): bug‑recall 31.4%–76.7% open‑ended;
    Hypothesis scaffolding lifts mid‑capability models >20pp.
  - ACL 2026 PROBE: +9.79% mutation score via property‑based refinement.
"""

from __future__ import annotations

import ast
import logging
import re
import tempfile
from pathlib import Path
from typing import Any

from harness.validation.sandbox_executor import SandboxExecutor

logger = logging.getLogger(__name__)


def _strategy_for_annotation(annotation: ast.expr | None) -> str:
    """Devuelve estrategia Hypothesis para una anotacion de tipo."""
    from harness.validation.pbt_templates import strategy_for_annotation

    return strategy_for_annotation(annotation)

# ---------------------------------------------------------------------------
# Constantes (sin magic numbers)
# ---------------------------------------------------------------------------

DEFAULT_MAX_EXAMPLES: int = 50  # máximo de casos @given (Hypothesis)
DEFAULT_MIN_EXAMPLES: int = 10  # mínimo para considerar validación
TIMEOUT_PER_EXAMPLE: float = 30.0  # segundos por hypothesis antes de abortar

# Palabras clave en docstrings que señalan invariantes candidatas
INVARIANT_KEYWORDS: frozenset[str] = frozenset({
    "devuelve", "resultado", "mismo", "identico", "tipo", "lista",
    "ordena", "filtra", "valida", "lanza", "excepcion",
})

# Helpers: extraccion de invariantes del docstring / AST


def _infer_pbt_hypotheses(
    func_source: str,
    invariants: list[str],
    max_examples: int = DEFAULT_MAX_EXAMPLES,
) -> list[str]:
    """Genera plantillas @given Hypothesis dirigidas por firma e invariantes."""
    from harness.validation.pbt_templates import infer_pbt_hypotheses

    return infer_pbt_hypotheses(func_source, invariants, max_examples)


def _extract_docstring_invariants(source: str) -> list[str]:
    """Extrae invariantes candidatas del docstring de funciones/modulo."""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        logger.warning(
            "Could not parse AST for invariants (WHAT=parse_error WHY=%s "
            "WHERE=_extract_docstring_invariants)", exc,
        )
        return []
    invariants: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Module)):
            doc = ast.get_docstring(node)
            if doc:
                for sentence in doc.split("."):
                    sentence = sentence.strip()
                    if any(kw in sentence.lower() for kw in INVARIANT_KEYWORDS):
                        invariants.append(sentence.strip())
    return invariants


# ---------------------------------------------------------------------------
# Ejecución de PBT stage (oráculo mecánico real)
# ---------------------------------------------------------------------------

def _run_hypothesis_in_subprocess(
    func_source: str,
    hypothesis_code: str,
    timeout: float,
) -> tuple[bool, str]:
    """Ejecuta una hypothesis real en subprocess aislado.

    Returns:
        (passed, mensaje). passed=True si la hypothesis se validó.
    """
    script = _build_script_with_present_tests(func_source, hypothesis_code)

    with tempfile.TemporaryDirectory() as tmp_dir:
        script_path = Path(tmp_dir) / "pbt_check.py"
        script_path.write_text(script, encoding="utf-8")
        try:
            result = SandboxExecutor().run_script(
                script_path, timeout_s=timeout, require_project_deps=True
            )
        except Exception as e:  # noqa: BLE001
            return False, f"{type(e).__name__}: {e}"

    if result.returncode == 124:
        return False, f"Timeout after {timeout}s"
    if result.returncode == 0:
        return True, ""
    return False, (result.stdout + result.stderr)[:300]


def _build_script_with_present_tests(
    func_source: str, hypothesis_code: str
) -> str:
    """Construye el script de ejecución invocando solo los tests definidos.

    Returns:
        Script Python completo listo para subprocess.
    """
    defined_tests = re.findall(r"def (test_\w+)", hypothesis_code)
    calls = "\n".join(f"        {name}()" for name in defined_tests)
    return (
        "import sys\n"
        "from hypothesis import given, settings, strategies as st\n"
        "import traceback\n"
        f"{func_source}\n"
        f"{hypothesis_code}\n"
        "def _main():\n"
        "    try:\n"
        f"{calls}\n"
        "    except Exception as e:\n"
        "        print(f'FALSIFYING: {e}')\n"
        "        traceback.print_exc()\n"
        "        sys.exit(1)\n"
        "    sys.exit(0)\n"
        "if __name__ == '__main__':\n"
        "    _main()\n"
    )


def run_pbt_stage(
    func_source: str,
    agent_name: str,
    max_examples: int = DEFAULT_MAX_EXAMPLES,
    timeout_per_example: float = TIMEOUT_PER_EXAMPLE,
) -> dict[str, Any]:
    """Ejecuta el stage PBT (hypothesis real en subproceso) y devuelve el reporte."""
    if not isinstance(func_source, str) or not func_source.strip():
        raise ValueError(
            "func_source must be a non-empty string. "
            "WHY: Sin codigo fuente no hay invariantes que validar. "
            "WHERE: pbt_stage.run_pbt_stage"
        )
    logger.info("Running PBT stage for agent=%s (max_examples=%d)", agent_name, max_examples)
    invariants, hypotheses = _prepare_hypotheses(func_source, agent_name, max_examples)
    if not hypotheses:
        return _no_hypotheses_report(len(invariants))
    execution_details, bugs_found = _evaluate_hypotheses(
        func_source, agent_name, hypotheses[:max_examples], timeout_per_example
    )
    all_passed = bugs_found == 0 and all(d["passed"] for d in execution_details)
    report: dict[str, Any] = {
        "passed": all_passed,
        "bugs_found": bugs_found,
        "invariants_detected": len(invariants),
        "hypotheses_generated": len(hypotheses),
        "execution_details": execution_details,
    }
    logger.info("Agent %s PBT stage complete: passed=%s, bugs_found=%d", agent_name, all_passed, bugs_found)
    return report


def _prepare_hypotheses(
    func_source: str, agent_name: str, max_examples: int
) -> tuple[list[str], list[str]]:
    """Extrae invariantes y genera hypotheses registrando el avance."""
    invariants = _extract_docstring_invariants(func_source)
    logger.info("Agent %s: %d invariants detected", agent_name, len(invariants))
    hypotheses = _infer_pbt_hypotheses(func_source, invariants, max_examples)
    logger.info("Agent %s: %d hypotheses generated", agent_name, len(hypotheses))
    return invariants, hypotheses


def _no_hypotheses_report(invariants_count: int) -> dict[str, Any]:
    """Reporte cuando no se generaron hypotheses (stage no-op)."""
    return {
        "passed": True,
        "bugs_found": 0,
        "invariants_detected": invariants_count,
        "hypotheses_generated": 0,
        "execution_details": [],
        "note": "No PBT hypotheses generated; skipping validation.",
    }


def _evaluate_hypotheses(
    func_source: str,
    agent_name: str,
    hypotheses: list[str],
    timeout_per_example: float,
) -> tuple[list[dict[str, Any]], int]:
    """Ejecuta cada hypothesis y devuelve ``(detalles, bugs_found)``."""
    details: list[dict[str, Any]] = []
    bugs_found = 0
    for hyp in hypotheses:
        name_match = re.search(r"def (test_\w+)", hyp)
        name = name_match.group(1) if name_match else "unknown"
        passed, error = _run_hypothesis_in_subprocess(func_source, hyp, timeout_per_example)
        if not passed:
            bugs_found += 1
            logger.warning(
                "PBT hypothesis fallo (agent=%s, %s): %s",
                agent_name, name, str(error)[:200],
            )
        details.append(
            {
                "hypothesis_name": name,
                "hypothesis": hyp[:80] + ("..." if len(hyp) > 80 else ""),
                "passed": passed,
                "error": error,
            }
        )
    return details, bugs_found
