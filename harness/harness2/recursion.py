"""Parallel and sequential task-level recursion (Harness2-inspired)."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any

from .components import HarnessTree, diff_summary
from .context import build, mission
from .probe import probe
from .proposer import Proposer, ProposerError
from .spec import RunView


@dataclass
class Stage:
    label: str
    dim: str
    harness: HarnessTree
    kept_base: bool = False
    fell_back: bool = False
    error: str = ""
    attempts: int = 0
    notes: str = ""


@dataclass
class ModeResult:
    mode: str
    task_id: str
    k: int
    stages: list[Stage] = field(default_factory=list)
    rollouts: dict[str, RunView] = field(default_factory=dict)
    finals: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return bool(self.finals) and not self.errors


STAGE_ATTEMPTS = 2


def _accept(base: HarnessTree, new: HarnessTree) -> tuple[bool, str]:
    changed = diff_summary(base, new)
    kept = not (changed["added"] or changed["removed"] or changed["modified"])
    return kept, ""


def _run_stage(
    *, label: str, dim: str, job: str, fallback: HarnessTree,
    proposer: Proposer, ctx_dir_base: str, task_id: str,
    rollouts: Sequence[RunView], executor: Callable[[str, Any], Any],
    improvement: Any = None,
) -> Stage:
    from pathlib import Path

    try:
        miss = _build_stage_mission(
            Path(ctx_dir_base) / label, task_id, job, rollouts, improvement
        )
    except Exception as exc:  # noqa: BLE001
        return Stage(
            label=label, dim=dim, harness=fallback.copy(),
            fell_back=True, error=f"build evidence: {exc}",
        )
    return _attempt_stage(label, dim, fallback, proposer, miss, task_id, executor)


def _build_stage_mission(
    ctx_dir: Any, task_id: str, job: str,
    rollouts: Sequence[RunView], improvement: Any,
) -> Any:
    """Construye la mision de una etapa aplicando la guia de mejora.

    Args:
        ctx_dir: Directorio de contexto de la etapa.
        task_id: ID de la tarea.
        job: Descripcion del trabajo.
        rollouts: Rollouts previos como evidencia.
        improvement: Objeto con ``guidance()`` o None.

    Returns:
        Mision construida para el proposer.
    """
    tree = build(ctx_dir, task_id, rollouts)
    if improvement is not None:
        guidance = improvement.guidance()
        if guidance:
            prompt = tree.get("system_prompt", "")
            tree.set("system_prompt", prompt + "\n\n" + guidance)
    return mission(tree, job=job)


def _propose_tree(
    proposer: Proposer, miss: Any, fallback: HarnessTree,
    label: str, attempt: int,
) -> HarnessTree:
    """Obtiene el arbol propuesto normalizado a HarnessTree.

    Args:
        proposer: Proposer usado para generar candidatos.
        miss: Mision construida para el proposer.
        fallback: Arbol base de respaldo.
        label: Etiqueta de la etapa.
        attempt: Numero de intento actual.

    Returns:
        Arbol propuesto como HarnessTree.
    """
    proposed = proposer.call(miss, fallback.to_dict(), f"{label}.a{attempt}")
    if isinstance(proposed, HarnessTree):
        return proposed
    if isinstance(proposed, dict):
        return HarnessTree.from_dict(proposed)
    return HarnessTree.from_dict(dict(proposed))


def _stage_attempt(
    label: str, fallback: HarnessTree, proposer: Proposer, miss: Any,
    task_id: str, executor: Callable[[str, Any], Any], attempt: int,
) -> tuple[HarnessTree | None, bool, str, bool]:
    """Ejecuta un intento de propuesta, aceptacion y probe de la etapa.

    Args:
        label: Etiqueta de la etapa.
        fallback / proposer / miss: contexto del arbol base y la propuesta.
        task_id / executor / attempt: contexto de ejecucion y numero de intento.

    Returns:
        (arbol si exito o None, kept, error, stop) del intento.
    """
    try:
        new_tree = _propose_tree(proposer, miss, fallback, label, attempt)
        kept, verr = _accept(fallback, new_tree)
        if verr:
            return None, False, verr, False
        rv = probe(executor, task_id, new_tree and label, new_tree)
        if rv.success:
            return new_tree, kept, "", False
        return None, False, f"probe failed: {rv.notes}", False
    except ProposerError as exc:
        return None, False, str(exc), True
    except Exception as exc:  # noqa: BLE001
        return None, False, str(exc), True


def _attempt_stage(
    label: str, dim: str, fallback: HarnessTree, proposer: Proposer, miss: Any,
    task_id: str, executor: Callable[[str, Any], Any]) -> Stage:
    """Intenta proponer y probar variantes; cae a ``fallback`` si todas fallan.

    Args:
        label: Etiqueta de la etapa.
        dim: Dimension de la etapa.
        fallback: Arbol base de respaldo.
        proposer: Proposer usado para generar candidatos.
        miss: Mision construida para el proposer.
        task_id: ID de la tarea.
        executor: Ejecutor ``(task_id, harness) -> dict``.

    Returns:
        Stage exitoso o con fallback a ``fallback``.
    """
    err = ""
    attempts = 0
    for attempt in range(1, STAGE_ATTEMPTS + 1):
        attempts = attempt
        tree, kept, err, stop = _stage_attempt(
            label, fallback, proposer, miss, task_id, executor, attempt)
        if tree is not None:
            return Stage(label=label, dim=dim, harness=tree,
                         kept_base=kept, attempts=attempts)
        if stop:
            break
    return Stage(label=label, dim=dim, harness=fallback.copy(),
                 fell_back=True, error=err, attempts=attempts)


def parallel_recursion(
    *, task_id: str, k: int, base_harness: HarnessTree,
    proposer: Proposer, executor: Callable[[str, Any], Any],
    job: str = "improve harness", improvement: Any = None,
) -> ModeResult:
    """Parallel recursion: probe k general + k domain candidates, compose k."""
    result = ModeResult(mode="parallel", task_id=task_id, k=k)
    base_rv = probe(executor, task_id, "base", base_harness)
    result.rollouts["base"] = base_rv
    stages = _run_parallel_stages(
        task_id=task_id, k=k, base_harness=base_harness, proposer=proposer,
        executor=executor, job=job, improvement=improvement,
        rollouts=[base_rv], result=result,
    )
    result.stages = stages
    _pick_parallel_final(result, stages)
    return result


def _stage_kwargs(
    lbl: str, base_harness: HarnessTree, proposer: Proposer, job: str,
    task_id: str, rollouts: Sequence[RunView],
    executor: Callable[[str, Any], Any], improvement: Any,
) -> dict[str, Any]:
    """Construye los kwargs de ``_run_stage`` para una etiqueta.

    Args:
        lbl: Etiqueta de la etapa (``gN`` o ``dN``).
        base_harness: Arbol base de respaldo.
        proposer: Proposer de candidatos.
        job: Descripcion del trabajo.
        task_id: ID de la tarea.
        rollouts: Rollouts previos como evidencia.
        executor: Ejecutor de la tarea.
        improvement: Mejora opcional con ``guidance()``.

    Returns:
        Dict de argumentos keyword para ``_run_stage``.
    """
    return {
        "label": lbl, "dim": "general" if lbl.startswith("g") else "domain",
        "job": job, "fallback": base_harness, "proposer": proposer,
        "ctx_dir_base": "ctx", "task_id": task_id, "rollouts": rollouts,
        "executor": executor, "improvement": improvement,
    }


def _run_parallel_stages(
    *, task_id: str, k: int, base_harness: HarnessTree,
    proposer: Proposer, executor: Callable[[str, Any], Any], job: str,
    improvement: Any, rollouts: list[RunView], result: ModeResult,
) -> list[Stage]:
    """Ejecuta en paralelo k etapas general y k de dominio.

    Args:
        task_id / k / base_harness / proposer / executor: contexto de ejecucion.
        job / improvement / rollouts / result: mision, evidencia y salida.
    Returns:
        Lista de Stage en orden de finalizacion.
    """
    labels = [f"g{i}" for i in range(k)] + [f"d{i}" for i in range(k)]
    stages: list[Stage] = []
    with ThreadPoolExecutor(max_workers=max(1, min(len(labels), 8))) as pool:
        futs = {
            pool.submit(
                _run_stage, **_stage_kwargs(
                    lbl, base_harness, proposer, job,
                    task_id, rollouts, executor, improvement,
                )
            ): lbl
            for lbl in labels
        }
        for fut in futs:
            st = fut.result()
            stages.append(st)
            result.rollouts[st.label] = probe(executor, task_id, st.label, st.harness)
    return stages


def _pick_parallel_final(result: ModeResult, stages: list[Stage]) -> None:
    """Elige el mejor stage exitoso o marca error si todos cayeron a base.

    Args:
        result: ModeResult a completar con ``finals``/``errors``.
        stages: Stages ejecutados.
    """
    successful = [s for s in stages if not s.fell_back]
    if successful:
        result.finals = [successful[0].label]
    else:
        result.finals = ["base"]
        result.errors.append("all stages fell back")


def sequential_recursion(
    *, task_id: str, k: int, base_harness: HarnessTree,
    proposer: Proposer, executor: Callable[[str, Any], Any],
    job: str = "improve harness", improvement: Any = None,
) -> ModeResult:
    """Sequential recursion: refine through k successive PPC steps."""
    result = ModeResult(mode="sequential", task_id=task_id, k=k)
    current = base_harness.copy()
    rollouts: list[RunView] = [probe(executor, task_id, "base", current)]
    result.rollouts["base"] = rollouts[0]
    for i in range(k):
        current = _run_sequential_step(
            i, task_id, job, current, proposer,
            executor, rollouts, result, improvement,
        )
    _pick_sequential_final(result)
    return result


def _run_sequential_step(
    index: int, task_id: str, job: str, current: HarnessTree,
    proposer: Proposer, executor: Callable[[str, Any], Any],
    rollouts: list[RunView], result: ModeResult, improvement: Any,
) -> HarnessTree:
    """Ejecuta un paso secuencial y registra su stage/rollout.

    Args:
        index / task_id / job: indice del paso y contexto de la tarea.
        current / proposer / executor: arbol vigente y ejecucion.
        rollouts / result / improvement: evidencia acumulada y salida.

    Returns:
        Arbol vigente actualizado tras el paso.
    """
    label = f"step{index}"
    st = _run_stage(
        label=label, dim="sequential", job=job, fallback=current,
        proposer=proposer, ctx_dir_base="ctx", task_id=task_id,
        rollouts=rollouts, executor=executor, improvement=improvement,
    )
    result.stages.append(st)
    if not st.fell_back:
        current = st.harness.copy()
    rv = probe(executor, task_id, label, current)
    rollouts.append(rv)
    result.rollouts[label] = rv
    return current


def _pick_sequential_final(result: ModeResult) -> None:
    """Elige el final secuencial y registra error si todos los pasos cayeron.

    Args:
        result: ModeResult con ``stages`` ya completados.
    """
    stages = result.stages
    if stages and not all(s.fell_back for s in stages):
        result.finals = [stages[-1].label]
        return
    result.finals = ["base"]
    if all(s.fell_back for s in stages):
        result.errors.append("all steps fell back")
