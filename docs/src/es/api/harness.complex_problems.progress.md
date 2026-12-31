<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.complex_problems.progress`

ProgressLedger monotono (ciclo 11.17 — AlphaProof Nexus).

## `ProgressLedger`

Ledger monotono id->evidencia con journal JSONL append-only.

### `mark\_solved(problem\_id: str, evidence: str) -> bool`

Registra un problema resuelto con su evidencia (idempotente).

**Parámetros:**

- `problem\_id`: Identificador estable del problema.
- `evidence`: Prueba/programa formal que lo resolvio.

**Retorna:** True si es la primera vez; False si ya estaba resuelto (la

**Retorna:** evidencia original se preserva, nunca se pisa).

**Lanza:**

- `ValueError`: Si el ID o la evidencia estan vacios.

### `is\_solved(problem\_id: str) -> bool`

True si el problema ya fue resuelto (monotonía).

### `evidence(problem\_id: str) -> str`

Evidencia preservada; KeyError si nunca se resolvio.

### `rollback(problem\_id: str) -> None`

Intento de reversar progreso: siempre error (monotonía fuerte).
