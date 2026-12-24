<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.batch_vote`

batch\_vote.py — Votacion k-en-1 con parametro n de la API (ADR-0073).

## `BatchVoteResult`

Resultado de una votacion k-en-1.

### `estimate\_savings(k: int) -> float`

Ahorro de input esperado al usar n=k vs k llamadas.

### `batch\_vote(prompt: str, complete\_fn, k: int, input\_tokens: int, output\_tokens: int, quorum\_ratio: float = DEFAULT\_QUORUM\_RATIO) -> BatchVoteResult`

Ejecuta k votos con input 1x (parametro n) o fallback kx.

## `StakeVoteResult`

Resultado de votacion ponderada por stakes (wagering, ADR-0085).

### `stake\_weighted\_vote(votes: tuple[str, ...], stakes: tuple[float, ...]) -> StakeVoteResult`

Votacion independiente ponderada por stakes de confianza (sin debate).
