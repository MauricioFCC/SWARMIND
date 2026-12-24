<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.test_reinforcement`

test\_reinforcement.py - H3 TestReinforcementLoop (arXiv 2607.23002).

## `SurvivingMutant`

Mutante superviviente detectado por el mutation testing.

### `summary() -> str`

Resume el mutante superviviente en una linea legible.

**Retorna:** Cadena con id, descripcion y localizacion del mutante.

## `ReinforcementReport`

Resultado del loop de refuerzo de tests.

### `render() -> str`

Renderiza el reporte en un texto legible para el guardian.

**Retorna:** Texto con metricas iniciales/finales y estado del refuerzo.

## `TestReinforcementLoop`

Loop Tester -> mutation -> Critic que refuerza tests contra mutantes vivos.

### `needs\_reinforcement(mutation\_score: float) -> bool`

Indica si el mutation score exige reforzar los tests.

**Parámetros:**

- `mutation\_score`: Mutation score actual en porcentaje (0..100).

**Retorna:** True si mutation\_score < MUTATION\_TARGET (85.0).

### `suggest\_tests\_for\_mutants(mutants: tuple[SurvivingMutant, ...]) -> tuple[str, ...]`

Genera SPEC de tests dirigidos para matar mutantes supervivientes.

**Parámetros:**

- `mutants`: Mutantes supervivientes detectados por mutation testing.

**Retorna:** Tupla con una sugerencia accionable por mutante.

### `reinforce(initial\_score: float, mutants: tuple[SurvivingMutant, ...], rounds: int = MAX\_ROUNDS) -> ReinforcementReport`

Simula el loop de refuerzo con un oraculo mecanico de kill rate.

### `render\_guidance(report: ReinforcementReport) -> str`

Renderiza instrucciones accionables para el guardian.

**Parámetros:**

- `report`: Reporte producido por reinforce().

**Retorna:** Texto con el umbral pendiente, los tests a anadir y el mensaje final.

### `verdict\_based\_guidance(mutation\_score: float, surviving\_mutants: int) -> str`

Guia segun el veredicto de robustez de tdd\_strict (sin modificarlo).
