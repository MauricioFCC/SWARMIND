<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.local_supervisor`

local\_supervisor.py — Cloud como guia: audita muestras locales (ADR-0084).

## `LocalSupervisor`

Supervisor cloud por muestreo con feedback a competencia.

### `observe(task\_id: str, agent: str, output: str, skill: str = 'general') -> bool \| None`

Observa una salida local; audita segun sample\_rate.
