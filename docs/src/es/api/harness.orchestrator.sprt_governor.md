<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.sprt_governor`

sprt\_governor.py — Gobernador SPRT: parada por score-juez + cap duro (ADR-0087).

## `GovernorDecision(enum.Enum)`

Decision del gobernador (enum inmutable).

## `SPRTGovernor`

Gobernador secuencial de rondas con umbral y cap duro.

### `observe(score: float) -> GovernorDecision`

Registra el score de la ronda y decide.

**Parámetros:**

- `score`: Score del juez [0, 1] de la ronda.

**Retorna:** STOP si score >= umbral o se agoto el cap; CONTINUE si no.
