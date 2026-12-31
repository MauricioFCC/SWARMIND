<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.complex_problems.p_ucb`

P-UCB sobre familias de sketches (ciclo 11.17 — AlphaProof Nexus).

## `PopulationUCB`

Seleccion UCB entre familias de sketches (fitness binario).

### `select() -> str`

Familia a probar: cobertura primero, despues UCB (empate -> orden).

### `record(arm: str, won: bool) -> None`

Registra el resultado binario de una tirada de ``arm``.

**Lanza:**

- `KeyError`: Si la familia no pertenece a la poblacion.
