<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.competence_model`

competence\_model.py — Beta posterior por (agente, skill) + Thompson (ADR-0075).

## `BetaPosterior`

Posterior Beta de un par (agente, skill).

### `evidence\_weight(smoothing: float = EVIDENCE\_SMOOTHING\_K) -> float`

Peso de confianza por evidencia acumulada: n/(n+k).

## `CompetenceModel`

Competencia (agente x skill) con Beta posteriors y Thompson sampling.

### `update(agent: str, skill: str, success: bool) -> None`

Actualiza la posterior con un execution trace.

### `posterior(agent: str, skill: str) -> BetaPosterior`

Posterior actual del par (agente, skill).

### `select(skill: str, cost\_weight: float = 0.0, costs: dict[str, float] \| None = None) -> str`

Selecciona agente con Thompson sampling (o utilidad costo-ajustada).

### `imp\_at\_k(metric\_fn, k: int) -> float`

Mejora transferente por experimento (HyperAgents imp@k).
