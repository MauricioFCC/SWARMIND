<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.playbooks`

playbooks.py — Router por intención y plan verificable (pstack adaptado).

## `Playbook`

Workflow mínimo para una intención.

### `select\_playbook(task: str) -> Playbook`

Elige el playbook por intención (determinista).

### `render\_plan(task: str, playbook: Playbook) -> str`

Renderiza el plan verificable de una tarea.
