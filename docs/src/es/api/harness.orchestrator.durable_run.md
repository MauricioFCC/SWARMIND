<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.durable_run`

Ejecucion durable con Resume Contract (spec frontera 11.15).

## `StepStatus(str, Enum)`

Estado durable de un paso dentro de un run.

## `ResumePlan`

Plan de reanudacion derivado SOLO del estado durable (determinista).

## `DurableRunStore`

Journal durable de runs con transiciones persistidas atomicamente.

### `start\_run(run\_id: str, steps: Sequence[str]) -> None`

Crea un run con todos sus pasos en PENDING (checkpoint inicial).

### `claim\_step(run\_id: str, step\_id: str) -> bool`

Reclama un paso ANTES de ejecutar su efecto (consume-once).

### `complete\_step(run\_id: str, step\_id: str, result: Any \| None = None) -> None`

Confirma un paso RUNNING como COMPLETED (efecto ya disparado).

### `resume\_plan(run\_id: str) -> ResumePlan`

Deriva el plan de reanudacion SOLO del estado durable.

### `consume\_event(run\_id: str, event\_id: str, answer: Any) -> bool`

Persiste la respuesta a un evento HITL (consume-once).

### `event\_answer(run\_id: str, event\_id: str) -> Any \| None`

Devuelve la respuesta persistida de un evento HITL (o None).
