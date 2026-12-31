<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.dream_replay`

dream\_replay.py — Replay offline de intentos ok/fail (ADR-0088, Dream-RSI).

## `ReplaySummary`

Agregado del replay offline.

### `dream\_replay(traces: list[dict[str, Any]]) -> ReplaySummary`

Compara salidas viejas vs nuevas sin ejecutar modelos.

**Parámetros:**

- `traces`: Lista de {id, input, old\_output, new\_output}.

**Retorna:** ReplaySummary con conteos.
