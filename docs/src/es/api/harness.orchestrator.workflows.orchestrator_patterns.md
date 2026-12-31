<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.orchestrator_patterns`

Orchestrator Patterns 2026 — Dynamic DAG + Conductor YAML workflows

## `DAGNode`

Un nodo en el DAG de orquestacion.

## `DAGEdge`

Una arista entre nodos del DAG.

## `DynamicDAG`

DAG generado dinámicamente a partir de una goal description.

### `parse\_goal\_to\_dag(goal: str, available\_agents: list[str]) -> DynamicDAG`

Convierte una goal description en un DAG dinamico plan -> exec -> verify.

### `load\_yaml\_workflow(yaml\_path: Path) -> DynamicDAG \| None`

Carga un workflow YAML estilo Conductor o None si el formato es invalido.

### `save\_yaml\_workflow(dag: DynamicDAG, yaml\_path: Path) -> bool`

Guarda un DynamicDAG a YAML compatible con load\_yaml\_workflow.

## `CheckpointRecord`

Un checkpoint delta (ún solo paso) persistido en disco.

## `DurableExecutionWAL`

Write-Ahead Log + snapshots para durable execution.

### `record\_step(step\_id: str, delta: dict[str, Any]) -> None`

Registra un delta incremental. Idempotente: si el step\_id ya existe,

### `resume(base\_snapshot\_seq: int \| None = None) -> dict[str, Any]`

Reconstruye el estado reaplicando deltas posteriores al snapshot base.

### `stats() -> dict[str, Any]`

Metricas de la instancia WAL.
