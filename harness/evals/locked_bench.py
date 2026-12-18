"""locked_bench.py — banco bloqueado por Harness Card (SP-02).

WHAT: ejecuta ``N`` tareas x ``trials`` con un ejecutor inyectado y reporta
pass rate agregado con intervalo de confianza 95% de Wilson.

WHY: comparar harnesses exige fijar el harness (``card_id``) y el protocolo
de muestreo; la literatura (arXiv:2605.23950, 2607.12227) muestra que sin
disclosure el número no es comparable.

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``. El ejecutor de modelo real es
externo (presupuesto/CI); este módulo no llama a ninguna LLM.

Complejidad: O(tasks x trials) tiempo, O(tasks x trials) resultados.
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

#: Valores z para IC95% por defecto.
Z_95: float = 1.96

#: Número de tareas del protocolo locked-harness de referencia.
DEFAULT_TASK_COUNT: int = 50

#: Ejecutor inyectado: (tarea, índice de trial) -> pass/fail.
BenchExecutor = Callable[["BenchTask", int], bool]


@dataclass(frozen=True)
class BenchTask:
    """Tarea verificable del banco.

    Args:
        task_id: Identificador único.
        prompt: Enunciado de la tarea.
        expected: Respuesta esperada (vacío si el verifier es externo).
        metadata: Pares clave/valor deterministas.
    """

    task_id: str
    prompt: str
    expected: str = ""
    metadata: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        """Valida identificador y prompt no vacíos."""
        if not self.task_id.strip() or not self.prompt.strip():
            raise ValueError("BenchTask requiere task_id y prompt no vacíos")


@dataclass(frozen=True)
class TrialResult:
    """Resultado de un trial.

    Args:
        task_id: Tarea ejecutada.
        trial: Índice del trial (0..trials-1).
        passed: True si el verifier aceptó.
    """

    task_id: str
    trial: int
    passed: bool


@dataclass(frozen=True)
class LockedBenchReport:
    """Reporte agregado del banco bloqueado.

    Args:
        card_id: Identidad del harness fijado (``HARNESS.json``).
        trials: Trials por tarea.
        passed: Trials aprobados.
        total: Trials ejecutados.
        pass_rate: passed / total.
        ci_low: Límite inferior IC95% (Wilson).
        ci_high: Límite superior IC95% (Wilson).
        results: Resultados individuales.
    """

    card_id: str
    trials: int
    passed: int
    total: int
    pass_rate: float
    ci_low: float
    ci_high: float
    results: tuple[TrialResult, ...]

    def to_dict(self) -> dict[str, object]:
        """Serializa el reporte a dict JSON-ready.

        Returns:
            Dict con resultados como lista.
        """
        data = asdict(self)
        data["results"] = [asdict(item) for item in self.results]
        return data


def wilson_interval(successes: int, total: int, z: float = Z_95) -> tuple[float, float]:
    """Intervalo de confianza de Wilson para una proporción.

    Args:
        successes: Aciertos (0..total).
        total: Observaciones (>0).
        z: Cuantil normal (1.96 para 95%).

    Returns:
        ``(low, high)`` acotado a [0, 1].

    Raises:
        ValueError: Si ``total <= 0``, ``successes`` fuera de rango o ``z <= 0``.
    """
    if total <= 0 or not 0 <= successes <= total or z <= 0:
        raise ValueError("wilson_interval invalido: revisa successes/total/z")
    phat = successes / total
    denom = 1.0 + z * z / total
    center = (phat + z * z / (2.0 * total)) / denom
    margin = z * math.sqrt(phat * (1.0 - phat) / total + z * z / (4.0 * total * total)) / denom
    low = 0.0 if successes == 0 else max(0.0, center - margin)
    high = 1.0 if successes == total else min(1.0, center + margin)
    return low, high


def make_demo_tasks(count: int = DEFAULT_TASK_COUNT) -> tuple[BenchTask, ...]:
    """Crea ``count`` tareas aritméticas deterministas de ejemplo.

    Args:
        count: Número de tareas (>=1).

    Returns:
        Tupla de tareas ``arith-i``.

    Raises:
        ValueError: Si ``count < 1``.
    """
    if count < 1:
        raise ValueError("count debe ser >= 1")
    return tuple(
        BenchTask(
            task_id=f"arith-{index:02d}",
            prompt=f"{index} + {index + 1}",
            expected=str(2 * index + 1),
        )
        for index in range(1, count + 1)
    )


def _parse_task_line(raw: str, number: int) -> BenchTask:
    """Convierte una línea JSONL en ``BenchTask``.

    Args:
        raw: Línea JSON.
        number: Número de línea para errores.

    Returns:
        ``BenchTask``.

    Raises:
        ValueError: Si el JSON es inválido.
        TypeError: Si el objeto o metadata tienen tipo inválido.
    """
    try:
        item = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"linea {number}: JSON invalido") from exc
    if not isinstance(item, dict):
        raise TypeError(f"linea {number}: se esperaba objeto")
    meta = item.get("metadata", {})
    if not isinstance(meta, dict):
        raise TypeError(f"linea {number}: metadata debe ser objeto")
    return BenchTask(
        task_id=str(item.get("task_id", "")),
        prompt=str(item.get("prompt", "")),
        expected=str(item.get("expected", "")),
        metadata=tuple(sorted((str(k), str(v)) for k, v in meta.items())),
    )


def load_tasks(path: Path) -> tuple[BenchTask, ...]:
    """Carga tareas desde JSONL.

    Args:
        path: Archivo JSONL con ``task_id``, ``prompt`` y opcionales.

    Returns:
        Tupla de ``BenchTask``.

    Raises:
        ValueError: Si el archivo está vacío o tiene JSON inválido.
    """
    tasks = [
        _parse_task_line(raw, number)
        for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if raw.strip()
    ]
    if not tasks:
        raise ValueError("archivo de tareas vacio")
    return tuple(tasks)


def _validate_bench(tasks: list[BenchTask], trials: int) -> None:
    """Valida tareas no vacías, ids únicos y trials >= 1.

    Args:
        tasks: Tareas.
        trials: Trials por tarea.

    Raises:
        ValueError: Si las entradas no son válidas.
    """
    ids = [task.task_id for task in tasks]
    if not tasks or len(ids) != len(set(ids)) or trials < 1:
        raise ValueError("run_bench invalido: tasks no vacio/ids unicos/trials >= 1")


def run_bench(
    tasks: tuple[BenchTask, ...] | list[BenchTask],
    executor: BenchExecutor,
    *,
    trials: int = 5,
    card_id: str = "",
) -> LockedBenchReport:
    """Ejecuta el banco bloqueado y calcula pass rate + IC95%.

    Args:
        tasks: Tareas no vacías con ``task_id`` único.
        executor: Callable determinista ``(task, trial) -> bool``.
        trials: Trials por tarea (>=1).
        card_id: Identificador del harness fijado.
    Returns:
        ``LockedBenchReport`` con IC de Wilson.
    Raises:
        ValueError: Si tasks está vacío, hay ids duplicados o trials < 1.
    """
    task_list = list(tasks)
    _validate_bench(task_list, trials)
    results = tuple(
        TrialResult(task.task_id, trial, bool(executor(task, trial))) for task in task_list for trial in range(trials)
    )
    passed = sum(1 for item in results if item.passed)
    total = len(results)
    low, high = wilson_interval(passed, total)
    return LockedBenchReport(
        card_id, trials, passed, total, round(passed / total, 6), round(low, 6), round(high, 6), results
    )


def _verify_numbers(data: Mapping[str, object]) -> list[str]:
    """Valida total, passed, pass_rate y CI.

    Args:
        data: Dict del reporte.

    Returns:
        Errores encontrados.
    """
    errors: list[str] = []
    total, passed = data.get("total"), data.get("passed")
    if not isinstance(total, int) or total <= 0:
        errors.append("total debe ser entero > 0")
    if not isinstance(passed, int) or not isinstance(total, int) or not 0 <= passed <= total:
        errors.append("passed fuera de rango")
    rate, low, high = data.get("pass_rate"), data.get("ci_low"), data.get("ci_high")
    if not all(isinstance(v, (int, float)) for v in (rate, low, high)):
        errors.append("pass_rate/ci_low/ci_high deben ser numericos")
        return errors
    if isinstance(passed, int) and isinstance(total, int) and total and abs(float(rate) - passed / total) > 1e-4:
        errors.append("pass_rate no coincide con passed/total")
    if not 0.0 <= float(low) <= float(high) <= 1.0:
        errors.append("intervalo CI invalido")
    return errors


def verify_report(data: Mapping[str, object]) -> list[str]:
    """Valida la coherencia de un reporte serializado.

    Args:
        data: Dict de ``LockedBenchReport.to_dict()``.

    Returns:
        Lista de incidencias (vacía si es válido).
    """
    errors = _verify_numbers(data)
    results = data.get("results")
    if not isinstance(results, list) or not results:
        errors.append("results debe ser lista no vacia")
    return errors


__all__ = [
    "DEFAULT_TASK_COUNT",
    "Z_95",
    "BenchExecutor",
    "BenchTask",
    "LockedBenchReport",
    "TrialResult",
    "load_tasks",
    "make_demo_tasks",
    "run_bench",
    "verify_report",
    "wilson_interval",
]
