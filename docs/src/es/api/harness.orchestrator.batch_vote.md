<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.batch_vote`

batch\_vote.py — Votacion k-en-1 con parametro n de la API (ADR-0073).

## `BatchVoteResult`

Resultado de una votacion k-en-1.

### `estimate\_savings(k: int) -> float`

Ahorro de input esperado al usar n=k vs k llamadas.

**Parámetros:**

- `k`: Numero de votos (>= 1).

**Retorna:** Fraccion de input ahorrada (0.0 con k=1; (k-1)/k en general).

**Lanza:**

- `ValueError`: Si k < 1 (WHAT+WHY+WHERE).

### `batch\_vote(prompt: str, complete\_fn, k: int, input\_tokens: int, output\_tokens: int, quorum\_ratio: float = DEFAULT\_QUORUM\_RATIO) -> BatchVoteResult`

Ejecuta k votos con input 1x (parametro n) o fallback kx.

**Parámetros:**

- `prompt`: Pregunta a votar (no vacia).
- `complete\_fn`: (prompt, n) -> list[str]; con k respuestas cobra input
1x; con 1 sola hace fallback a k llamadas secuenciales.
- `k`: Numero de votos; input\_tokens/output\_tokens: contabilidad.
- `quorum\_ratio`: Fraccion minima de votos para el quorum.

**Retorna:** BatchVoteResult con votos, mayoria, quorum y contabilidad.

## `StakeVoteResult`

Resultado de votacion ponderada por stakes (wagering, ADR-0085).

### `stake\_weighted\_vote(votes: tuple[str, ...], stakes: tuple[float, ...]) -> StakeVoteResult`

Votacion independiente ponderada por stakes de confianza (sin debate).

**Parámetros:**

- `votes`: Respuestas (una por agente).
- `stakes`: Confianza 0..1 por voto (misma longitud).

**Retorna:** StakeVoteResult con ganador, stake total y pesos.

**Lanza:**

- `ValueError`: Si longitudes difieren o stakes fuera de [0, 1].
