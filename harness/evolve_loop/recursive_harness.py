"""Recursive harnessing integration (Harness2-inspired) for SWARMIND evolve loop."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from harness.harness2 import HarnessTree, ImprovementHarness, Proposer
from harness.harness2.recursion import ModeResult, parallel_recursion, sequential_recursion


def _build_recursion_budget(
    budget_cls: type[Any], max_depth: int | None, max_tokens: int | None,
    timeout_sec: float | None,
) -> Any:
    """Construye ``RecursionBudget`` aplicando los overrides no nulos.

    Args:
        budget_cls: Clase ``RecursionBudget`` importada en tiempo de llamada.
        max_depth: Profundidad maxima o None.
        max_tokens: Tokens maximos o None.
        timeout_sec: Timeout en segundos o None.

    Returns:
        Instancia de presupuesto configurada.
    """
    budget = budget_cls()
    if max_depth is not None:
        budget.max_depth = max_depth
    if max_tokens is not None:
        budget.max_tokens = max_tokens
    if timeout_sec is not None:
        budget.timeout_sec = timeout_sec
    return budget


def _executor_score(
    task_id: str, base_harness: HarnessTree,
    executor: Callable[[str, Any], Any],
) -> Callable[[int, Any], float]:
    """Crea la funcion de score por defecto basada en el ejecutor.

    Args:
        task_id: Identificador de la tarea.
        base_harness: Harness base evaluado.
        executor: Ejecutor de probes.

    Returns:
        Funcion ``(depth, state) -> float`` con el score del ejecutor.
    """
    def score_fn(depth: int, state: Any) -> float:
        """Evalua el ejecutor y devuelve 1.0 en exito o 0.0 en fallo."""
        try:
            rv = executor(task_id, base_harness)
            return 1.0 if getattr(rv, "success", False) else 0.0
        except Exception:  # noqa: BLE001
            return 0.0
    return score_fn


class RecursiveHarness:
    """Wraps Harness2 recursive harnessing for SWARMIND self-improvement."""

    def __init__(self, base_dir: Path | str, proposer_fn: Callable[[str, Any, str], Any]) -> None:
        self.improvement = ImprovementHarness(base_dir)
        self.proposer = Proposer(call_fn=proposer_fn)

    def run(
        self,
        task_id: str,
        base_harness: HarnessTree,
        executor: Callable[[str, Any], Any],
        *,
        mode: str = "parallel",
        k: int = 1,
        job: str = "improve harness",
    ) -> ModeResult:
        if mode == "sequential":
            return sequential_recursion(
                task_id=task_id,
                k=k,
                base_harness=base_harness,
                proposer=self.proposer,
                executor=executor,
                job=job,
                improvement=self.improvement,
            )
        return parallel_recursion(
            task_id=task_id,
            k=k,
            base_harness=base_harness,
            proposer=self.proposer,
            executor=executor,
            job=job,
            improvement=self.improvement,
        )

    def run_bounded(
        self,
        task_id: str,
        base_harness: HarnessTree,
        executor: Callable[[str, Any], Any],
        *,
        score_fn: Callable[[int, Any], float] | None = None,
        max_depth: int | None = None,
        max_tokens: int | None = None,
        timeout_sec: float | None = None,
    ) -> dict[str, Any]:
        """Ejecuta la recursion con limites de recursos (Spec recursive-harness).

        Args:
            task_id: Identificador de la tarea.
            base_harness: Harness base.
            executor: Ejecutor de probes.
            score_fn: Funcion de score (depth, state) -> float.
            max_depth: Profundidad maxima.
            max_tokens: Tokens maximos.
            timeout_sec: Timeout en segundos.

        Returns:
            Resultado de BoundedRecursion.run().
        """
        from .bounded_recursion import BoundedRecursion, RecursionBudget
        budget = _build_recursion_budget(RecursionBudget, max_depth, max_tokens, timeout_sec)
        score = score_fn or _executor_score(task_id, base_harness, executor)
        return BoundedRecursion(score_fn=score, budget=budget).run(initial=base_harness)

    def adopt(self, harness_id: str, tree: HarnessTree, *, lesson: str = "") -> None:
        self.improvement.update(harness_id, tree, lesson=lesson)

    def guidance(self) -> str:
        return self.improvement.guidance()
