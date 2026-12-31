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

**Parámetros:**

- `run\_id`: Identificador unico del run.
- `steps`: Pasos del run en orden de ejecucion.

**Lanza:**

- `ValueError`: Si el run ya existe (no se pisa estado durable).

### `claim\_step(run\_id: str, step\_id: str) -> bool`

Reclama un paso ANTES de ejecutar su efecto (consume-once).

**Parámetros:**

- `run\_id`: Run del paso.
- `step\_id`: Paso a reclamar.

**Retorna:** True si este caller gano el claim; False si el paso ya estaba

**Retorna:** el perdedor NO ejecuta el efecto.

### `complete\_step(run\_id: str, step\_id: str, result: Any \| None = None) -> None`

Confirma un paso RUNNING como COMPLETED (efecto ya disparado).

**Parámetros:**

- `run\_id`: Run del paso.
- `step\_id`: Paso completado.
- `result`: Resultado JSON-serializable opcional del paso.

**Lanza:**

- `ValueError`: Si el paso no esta RUNNING (complete sin claim rompe
effect exactly-once).

### `resume\_plan(run\_id: str) -> ResumePlan`

Deriva el plan de reanudacion SOLO del estado durable.

**Parámetros:**

- `run\_id`: Run a planificar.

**Retorna:** Plan determinista: PENDING -> ``reexecute``, RUNNING ->

**Retorna:** ``indeterminate`` (posible efecto a medias, decision del caller),

**Retorna:** COMPLETED -> ``completed``.

**Lanza:**

- `ValueError`: Si el run no existe.

### `consume\_event(run\_id: str, event\_id: str, answer: Any) -> bool`

Persiste la respuesta a un evento HITL (consume-once).

**Parámetros:**

- `run\_id`: Run dueno del evento.
- `event\_id`: Evento/interupcion (p. ej. ``approval-1``).
- `answer`: Respuesta JSON-serializable del racer ganador.

**Retorna:** True si esta respuesta fue la primera (y unica persistida);

**Retorna:** False si el evento ya tenia respuesta.

### `event\_answer(run\_id: str, event\_id: str) -> Any \| None`

Devuelve la respuesta persistida de un evento HITL (o None).

**Parámetros:**

- `run\_id`: Run dueno del evento.
- `event\_id`: Evento consultado.

**Retorna:** Respuesta del racer ganador; None si nadie ha respondido.
