<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.adversarial_table`

adversarial\_table.py — Mesa adversarial ejecutable (MESA, ADR-0087).

### `triage(task: str, difficulty: str) -> str`

Triaje facil/duro de la tarea (encuadre MESA).

## `TableMinutes`

Acta de la mesa (mayoria + minoria, Habermas).

## `AdversarialTable`

Mesa adversarial de 3+ voces con juez y cap de rondas.

### `run(task: str) -> TableMinutes`

Ejecuta la mesa: R0 -> [R1 -> R2] -> veredicto + acta.
