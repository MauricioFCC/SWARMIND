<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.latency_aware`

CriticalPath — Latency-Aware Orchestration (LAMaS-lite, ADR-0034).

## `CriticalPath`

Analizador de ruta crítica sobre un plan de subtasks.

### `longest\_path(subtasks: list) -> tuple[list[str], float]`

Calcula el camino más largo del DAG (ruta crítica).

### `compute(subtasks: list) -> dict`

Computa la ruta crítica y la expone como dict.

### `optimize(subtasks: list) -> list`

Reordena los subtasks priorizando la ruta crítica.

### `parallelizable\_pairs(subtasks: list) -> list[tuple[str, str]]`

Pares de subtasks independientes (ejecutables en paralelo).
