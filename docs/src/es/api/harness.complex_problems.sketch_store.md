<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.complex_problems.sketch_store`

SketchStore con ratings Elo (ciclo 11.17 — AlphaProof Nexus).

## `Sketch`

Sketch formal candidato con rating Elo (frozen).

## `SketchStore`

Poblacion de sketches con resultados binarios verificados.

### `add(sketch: Sketch) -> bool`

Agrega un sketch; los IDs duplicados se rechazan sin pisar.

**Lanza:**

- `ValueError`: Si el sketch\_id es la cadena vacia.

### `get(sketch\_id: str) -> Sketch`

Devuelve el sketch; KeyError si el ID no existe.

### `record\_result(winner\_id: str, loser\_id: str) -> None`

Actualiza Elo con una partida binaria (ganador verifica, perdedor no).

**Lanza:**

- `ValueError`: Si es self-play (mismo sketch).
- `KeyError`: Si algun ID no existe.

### `top(k: int) -> tuple[Sketch, ...]`

Top-k por rating (empates: orden alfabetico de ID, determinista).
