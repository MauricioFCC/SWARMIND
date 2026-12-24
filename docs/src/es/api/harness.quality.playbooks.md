<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.playbooks`

playbooks.py — Router por intención y plan verificable (pstack adaptado).

## `Playbook`

Workflow mínimo para una intención.

### `select\_playbook(task: str) -> Playbook`

Elige el playbook por intención (determinista).

**Parámetros:**

- `task`: Texto de la tarea.

**Retorna:** El playbook cuyo trigger aparece antes en el texto; si hay empate gana

**Retorna:** el orden de ``PLAYBOOKS``; sin señal, ``feature``.

### `render\_plan(task: str, playbook: Playbook) -> str`

Renderiza el plan verificable de una tarea.

**Parámetros:**

- `task`: Tarea original.
- `playbook`: Playbook elegido.

**Retorna:** Markdown determinista (sin fecha, host ni rutas).
