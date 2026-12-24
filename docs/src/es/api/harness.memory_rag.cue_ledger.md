<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.cue_ledger`

cue\_ledger.py — Memoria cue-anchored con dedup de inyecciones (ADR-0074).

## `CueEntry`

Un hecho cue-anchored con procedencia.

### `is\_expired(now: float) -> bool`

True si el TTL vencio respecto a ``now``.

### `valid\_at(iso\_date: str) -> bool`

True si el hecho es valido en la fecha ISO dada (bitemporal).

## `CueLedger`

Ledger cue-anchored: indice compacto, dedup, staleness y reset.

### `register(cue: str, source: str, ttl\_s: float \| None = None, valid\_from: str \| None = None, valid\_to: str \| None = None) -> CueEntry`

Registra un hecho con su procedencia, TTL y validez bitemporal.

### `render\_index() -> str`

Renderiza el indice compacto (cue + procedencia).

### `inject(session\_id: str) -> str`

Inyecta el indice para la sesion con dedup de inyecciones.

### `stale\_cues() -> list[CueEntry]`

Cues cuyo source cambio desde el registro (staleness check).

### `valid\_at(iso\_date: str) -> list[CueEntry]`

Cues validos en la fecha ISO dada (tiempo bitemporal).

### `reset() -> None`

Limpia el dedup (llamar tras cada compaction/re-anchor).
