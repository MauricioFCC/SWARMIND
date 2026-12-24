<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.swarm_mode`

SwarmMode — Ejecucion paralela de agentes en flota (inspirado en CodeWhale fleet).

## `SwarmTask`

Tarea individual dentro de un swarm de agentes.

## `SwarmResult`

Resultado de la ejecucion de una tarea en el swarm.

## `SwarmMode`

Orquestador de ejecucion paralela de agentes en flota (swarm).

### `run(tasks: list[SwarmTask]) -> list[SwarmResult]`

Ejecuta una lista de tareas en paralelo usando un pool de hilos.

### `consolidate(results: list[SwarmResult]) -> str`

Consolida los resultados del swarm en un reporte legible.
