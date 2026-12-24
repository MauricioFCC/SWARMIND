<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.cue_ledger`

cue\_ledger.py — Memoria cue-anchored con dedup de inyecciones (ADR-0074).

## `CueEntry`

Un hecho cue-anchored con procedencia.

### `is\_expired(now: float) -> bool`

True si el TTL vencio respecto a ``now``.

**Parámetros:**

- `now`: Timestamp actual del clock.

**Retorna:** False si no tiene TTL o aun esta vigente.

### `valid\_at(iso\_date: str) -> bool`

True si el hecho es valido en la fecha ISO dada (bitemporal).

**Parámetros:**

- `iso\_date`: Fecha YYYY-MM-DD a evaluar.

**Retorna:** True si valid\_from <= fecha < valid\_to (None = abierto).

## `CueLedger`

Ledger cue-anchored: indice compacto, dedup, staleness y reset.

### `register(cue: str, source: str, ttl\_s: float \| None = None, valid\_from: str \| None = None, valid\_to: str \| None = None) -> CueEntry`

Registra un hecho con su procedencia, TTL y validez bitemporal.

**Parámetros:**

- `cue`: Hecho corto; source: ruta o id de procedencia.
- `ttl\_s`: TTL en segundos (None = no expira).
- `valid\_from`: Inicio de validez ISO; valid\_to: fin ISO.

### `render\_index() -> str`

Renderiza el indice compacto (cue + procedencia).

**Retorna:** Texto del indice (una linea por cue) o "" si el ledger esta vacio.

### `inject(session\_id: str) -> str`

Inyecta el indice para la sesion con dedup de inyecciones.

**Parámetros:**

- `session\_id`: Identificador de la sesion (no vacio).

**Retorna:** Indice compacto ("" si ya se injecto esta version).

**Lanza:**

- `ValueError`: Si session\_id esta vacio (WHAT+WHY+WHERE).

### `stale\_cues() -> list[CueEntry]`

Cues cuyo source cambio desde el registro (staleness check).

**Retorna:** Lista de CueEntry con hash distinto al del source actual.

### `valid\_at(iso\_date: str) -> list[CueEntry]`

Cues validos en la fecha ISO dada (tiempo bitemporal).

**Parámetros:**

- `iso\_date`: Fecha YYYY-MM-DD a evaluar.

**Retorna:** Entradas vigentes ese dia (orden de registro).

### `reset() -> None`

Limpia el dedup (llamar tras cada compaction/re-anchor).
