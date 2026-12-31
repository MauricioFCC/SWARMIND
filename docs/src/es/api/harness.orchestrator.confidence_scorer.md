<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.confidence_scorer`

Confidence Scorer — Evaluates confidence of agent outputs using heuristic signals.

## `ConfidenceScore`

Result of a confidence evaluation.

### `to\_dict() -> dict[str, Any]`

_Sin docstring._

## `ConfidenceScorer`

Evaluates confidence of agent outputs using multiple heuristic signals.

### `score\_completion(task: str, result: str, agent: str = '', duration\_ms: float = 0.0) -> ConfidenceScore`

Score a single agent completion using heuristic signals.

**Parámetros:**

- `task`: The original task description.
- `result`: The agent's output/result.
- `agent`: Agent name (for potential agent-specific tuning).
- `duration\_ms`: Execution duration in milliseconds.

**Retorna:** ConfidenceScore with aggregated score and reasoning.

### `score\_debate\_agreement(outputs: dict[str, str]) -> ConfidenceScore`

Score agreement across multiple agent outputs on the same topic.

**Parámetros:**

- `outputs`: Mapping of agent\_name -> output\_text.

**Retorna:** ConfidenceScore based on inter-agent agreement.
