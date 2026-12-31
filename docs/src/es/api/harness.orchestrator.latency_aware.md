<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.latency_aware`

CriticalPath — Latency-Aware Orchestration (LAMaS-lite, ADR-0034).

## `CriticalPath`

Analizador de ruta crítica sobre un plan de subtasks.

### `longest\_path(subtasks: list) -> tuple[list[str], float]`

Calcula el camino más largo del DAG (ruta crítica).

**Parámetros:**

- `subtasks`: lista de subtasks con .id, .dependencies y
opcionalmente .estimated\_latency\_ms.

**Retorna:** (lista de ids en la ruta crítica, longitud total estimada).

### `compute(subtasks: list) -> dict`

Computa la ruta crítica y la expone como dict.

**Parámetros:**

- `subtasks`: lista de subtasks.

**Retorna:** Dict con critical\_path (list[str]), critical\_ids (set serializable

**Retorna:** como list) y estimated\_latency\_ms (float).

### `optimize(subtasks: list) -> list`

Reordena los subtasks priorizando la ruta crítica.

**Parámetros:**

- `subtasks`: lista de subtasks.

**Retorna:** Nueva lista con el mismo conjunto de subtasks (orden priorizado).

### `parallelizable\_pairs(subtasks: list) -> list[tuple[str, str]]`

Pares de subtasks independientes (ejecutables en paralelo).

**Parámetros:**

- `subtasks`: lista de subtasks.

**Retorna:** Lista de tuplas (id\_a, id\_b) ordenadas, sin duplicados invertidos.
