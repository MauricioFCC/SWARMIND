<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.local_supervisor`

local\_supervisor.py — Cloud como guia: audita muestras locales (ADR-0084).

## `LocalSupervisor`

Supervisor cloud por muestreo con feedback a competencia.

### `observe(task\_id: str, agent: str, output: str, skill: str = 'general') -> bool \| None`

Observa una salida local; audita segun sample\_rate.

**Parámetros:**

- `task\_id`: ID de la tarea (para el juez).
- `agent`: Agente local que produjo la salida.
- `output`: Texto producido.
- `skill`: Skill para el registro de competencia.

**Retorna:** Veredicto (True/False) si se audito; None si no toco muestreo.
