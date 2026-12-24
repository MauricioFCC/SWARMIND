<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.test_reinforcement`

test\_reinforcement.py - H3 TestReinforcementLoop (arXiv 2607.23002).

## `SurvivingMutant`

Mutante superviviente detectado por el mutation testing.

### `summary() -> str`

Resume el mutante superviviente en una linea legible.

## `ReinforcementReport`

Resultado del loop de refuerzo de tests.

### `render() -> str`

Renderiza el reporte en un texto legible para el guardian.

## `TestReinforcementLoop`

Loop Tester -> mutation -> Critic que refuerza tests contra mutantes vivos.

### `needs\_reinforcement(mutation\_score: float) -> bool`

Indica si el mutation score exige reforzar los tests.

### `suggest\_tests\_for\_mutants(mutants: tuple[SurvivingMutant, ...]) -> tuple[str, ...]`

Genera SPEC de tests dirigidos para matar mutantes supervivientes.

### `reinforce(initial\_score: float, mutants: tuple[SurvivingMutant, ...], rounds: int = MAX\_ROUNDS) -> ReinforcementReport`

Simula el loop de refuerzo con un oraculo mecanico de kill rate.

### `render\_guidance(report: ReinforcementReport) -> str`

Renderiza instrucciones accionables para el guardian.

### `verdict\_based\_guidance(mutation\_score: float, surviving\_mutants: int) -> str`

Guia segun el veredicto de robustez de tdd\_strict (sin modificarlo).
