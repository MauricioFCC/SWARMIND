<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.parallel_executor`

ParallelExecutor — Fan-out paralelo nativo + votacion gobernada.

## `ParallelTask`

Tarea independiente para ejecucion en paralelo.

## `ParallelResult`

Resultado de una ejecucion en paralelo.

## `VotingOutcome`

Resultado de la votacion (mayoria por similitud).

## `ParallelExecutor`

Ejecuta tasks en paralelo con voting gobernado opcional.

### `run\_parallel(tasks: list[ParallelTask], agent\_role: str = '\*') -> list[ParallelResult]`

Ejecuta N tasks independientes en paralelo.

**Parámetros:**

- `tasks`: Tareas independientes a ejecutar.
- `agent\_role`: Rol por defecto si la task no especifica uno.

**Retorna:** Lista de ParallelResult (mismo orden que tasks).

### `vote\_on\_task(task: ParallelTask, n: int = DEFAULT\_VOTE\_N, score\_threshold: float = VOTE\_SCORE\_THRESHOLD, min\_confidence: float = VOTE\_MIN\_CONFIDENCE, baseline\_success: float \| None = None) -> VotingOutcome`

Ejecuta con votacion gobernada (solo si el gate lo justifica).

**Retorna:** VotingOutcome con ganador, gate\_applied y metricas.

### `vote(results: list[ParallelResult]) -> VotingOutcome`

Vota por mayoria de similitud entre outputs.

**Retorna:** VotingOutcome con winner (None si no hay resultados).

### `get\_stats() -> dict[str, Any]`

Metricas acumuladas para monitoreo (fan\_out, tokens, voting).

**Retorna:** Dict con: total\_attempts, total\_tokens, total\_duration\_ms,

**Retorna:** voting\_events, fan\_out\_factor, tokens\_per\_parallel\_agent.

### `reset\_stats() -> None`

Limpia las metricas acumuladas.

### `n\_extra(voting\_events: int) -> int`

Cuantos intentos extra generaron los eventos de voting.
