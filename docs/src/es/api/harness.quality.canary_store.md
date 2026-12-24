<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.canary_store`

canary\_store.py — Registro append-only de resultados por variante y etapa.

## `CanaryOutcome`

Resultado de una sesión en una variante.

### `to\_dict() -> dict[str, object]`

Serializa el registro.

## `StageCounts`

Conteos agregados de una etapa.

## `CanaryStore`

Almacén append-only de outcomes del canary.

### `record(variant: str, stage: int, success: bool, critical: bool = False) -> CanaryOutcome`

Registra un resultado y lo persiste.

### `counts(variant: str, stage: int) -> StageCounts`

Resume los conteos de una variante en una etapa.

### `variants() -> tuple[str, ...]`

Variantes registradas (orden estable).

### `all\_counts(variant: str) -> dict[int, StageCounts]`

Conteos por etapa de una variante.
