<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.cost_policy`

Politica de costos para routeo de modelos (ciclo 11.19 — ADR fr-0001).

## `TierCost`

Precio USD por millon de tokens de un tier de la escalera.

### `estimated\_cost\_usd(tier: str, input\_tokens: int, output\_tokens: int, price\_table: dict[str, TierCost] \| None = None) -> float`

Costo USD estimado de una llamada al ``tier``.

**Parámetros:**

- `tier`: Tier de ``TIER\_ORDER\_COST``.
- `input\_tokens`: Tokens de entrada estimados.
- `output\_tokens`: Tokens de salida estimados.
- `price\_table`: Precios por tier (default ``COST\_PRICE\_TABLE``).

**Retorna:** Costo en USD (float, >= 0).

**Lanza:**

- `ValueError`: Si el tier es desconocido.

### `should\_escalate\_via\_standard(first\_cost: float, frontier\_cost: float, threshold: float = COST\_ESCALATION\_THRESHOLD\_USD) -> bool`

¿Intentar un tier ``standard`` antes de saltar a ``frontier``?

**Parámetros:**

- `first\_cost`: Costo USD del intento small ya ejecutado.
- `frontier\_cost`: Costo USD estimado del intento frontier.
- `threshold`: Umbral USD (default ``COST\_ESCALATION\_THRESHOLD\_USD``).

**Retorna:** True si conviene intentar ``standard`` antes que ``frontier``.

### `route\_for\_complexity(complexity\_score: int, estimated\_output\_tokens: int, free\_max\_complexity: int = FREE\_TIER\_MAX\_COMPLEXITY, free\_max\_output\_tokens: int = FREE\_MAX\_OUTPUT\_TOKENS) -> str`

Tier inicial por complejidad (ADR mejora 2: free para lo trivial).

**Parámetros:**

- `complexity\_score`: Score de complejidad (0-10).
- `estimated\_output\_tokens`: Output estimado de la tarea.
- `free\_max\_complexity`: Complejidad maxima para tier free.
- `free\_max\_output\_tokens`: Output maximo para tier free.

**Retorna:** Tier ``"free"``, ``"standard"`` o ``"frontier"``.

### `veto\_output\_budget(model: str, estimated\_output\_tokens: int, veto\_models: frozenset[str] = OUTPUT\_BUDGET\_VETO\_MODELS, veto\_threshold\_tokens: int = OUTPUT\_BUDGET\_VETO\_TOKENS, force\_tier: bool = False) -> bool`

¿Vetar ``model`` por presupuesto de salida excesivo (ADR mejora 5)?

**Parámetros:**

- `model`: Nombre del modelo candidato.
- `estimated\_output\_tokens`: Output estimado de la tarea.
- `veto\_models`: Modelos de costo de salida ultra-alto.
- `veto\_threshold\_tokens`: Output maximo antes de aplicar el veto.
- `force\_tier`: Escape hatch explicito del usuario (anula el veto).

**Retorna:** True si el modelo esta vetado para esta tarea.

### `pick\_voting\_tier(gate\_score: int, confidence: float, cheap\_input\_tiers: tuple[str, ...] = VOTING\_CHEAP\_TIERS, price\_table: dict[str, TierCost] \| None = None) -> str \| None`

Tier para votacion k-in-1 economico (ADR mejora 4).

**Parámetros:**

- `gate\_score`: Score del gate de verificacion (0-100).
- `confidence`: Confidence del modelo (0.0-1.0).
- `cheap\_input\_tiers`: Tiers candidatos de input barato.
- `price\_table`: Precios por tier (default ``COST\_PRICE\_TABLE``).

**Retorna:** Tier elegido (el de menor ``input\_per\_mtok``) o None si no vota.
