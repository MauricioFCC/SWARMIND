<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.cost_policy`

Politica de costos para routeo de modelos (ciclo 11.19 — ADR fr-0001).

## `TierCost`

Precio USD por millon de tokens de un tier de la escalera.

### `estimated\_cost\_usd(tier: str, input\_tokens: int, output\_tokens: int, price\_table: dict[str, TierCost] \| None = None) -> float`

Costo USD estimado de una llamada al ``tier``.

### `should\_escalate\_via\_standard(first\_cost: float, frontier\_cost: float, threshold: float = COST\_ESCALATION\_THRESHOLD\_USD) -> bool`

¿Intentar un tier ``standard`` antes de saltar a ``frontier``?

### `route\_for\_complexity(complexity\_score: int, estimated\_output\_tokens: int, free\_max\_complexity: int = FREE\_TIER\_MAX\_COMPLEXITY, free\_max\_output\_tokens: int = FREE\_MAX\_OUTPUT\_TOKENS) -> str`

Tier inicial por complejidad (ADR mejora 2: free para lo trivial).

### `veto\_output\_budget(model: str, estimated\_output\_tokens: int, veto\_models: frozenset[str] = OUTPUT\_BUDGET\_VETO\_MODELS, veto\_threshold\_tokens: int = OUTPUT\_BUDGET\_VETO\_TOKENS, force\_tier: bool = False) -> bool`

¿Vetar ``model`` por presupuesto de salida excesivo (ADR mejora 5)?

### `pick\_voting\_tier(gate\_score: int, confidence: float, cheap\_input\_tiers: tuple[str, ...] = VOTING\_CHEAP\_TIERS, price\_table: dict[str, TierCost] \| None = None) -> str \| None`

Tier para votacion k-in-1 economico (ADR mejora 4).
