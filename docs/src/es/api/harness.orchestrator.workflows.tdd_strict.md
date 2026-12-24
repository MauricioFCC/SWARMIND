<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.tdd_strict`

tdd\_strict.py - Workflow TDD estricto (ADR-0033): Spec-First, Code-Second.

## `TDDPhase(Enum)`

Fases del ciclo TDD estricto con su prohibicion de oro asociada.

## `TDDLevel`

Nivel del DAG TDD estricto: agentes, objetivo, fase y prohibicion.

## `TDDStrictDAG`

DAG TDD estricto de 3 niveles (ADR-0033) y su validacion de estructura.

### `validate() -> tuple[bool, str]`

Valida que la estructura del DAG es la canonica del ADR-0033.

### `build\_tdd\_dag() -> dict[str, Any]`

Construye el DAG TDD estricto completo en formato dict.

## `TestConfidenceReport`

Reporte de confianza del nivel Confianza (coordinator, sin codigo).

### `render() -> str`

Genera el Test Confidence Report en el formato canonico del ADR-0033.

## `TDDGate`

Validacion determinista de fases: bloquea violaciones de las reglas de oro.

### `validate\_phase(phase: TDDPhase, test\_files\_modified: bool, src\_files\_modified: bool) -> tuple[bool, str]`

Valida que una fase no viole su prohibicion de oro.
