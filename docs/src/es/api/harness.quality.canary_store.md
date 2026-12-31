<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.canary_store`

canary\_store.py — Registro append-only de resultados por variante y etapa.

## `CanaryOutcome`

Resultado de una sesión en una variante.

### `to\_dict() -> dict[str, object]`

Serializa el registro.

**Retorna:** Dict listo para JSONL.

## `StageCounts`

Conteos agregados de una etapa.

## `CanaryStore`

Almacén append-only de outcomes del canary.

### `record(variant: str, stage: int, success: bool, critical: bool = False) -> CanaryOutcome`

Registra un resultado y lo persiste.

**Parámetros:**

- `variant`: Nombre del prompt/skill.
- `stage`: Exposición (1..100).
- `success`: Resultado de la sesión.
- `critical`: Fallo crítico (fuerza rollback).

**Retorna:** El registro creado.

**Lanza:**

- `ValueError`: Si la variante está vacía o la etapa está fuera de rango.

### `counts(variant: str, stage: int) -> StageCounts`

Resume los conteos de una variante en una etapa.

**Parámetros:**

- `variant`: Variante a resumir.
- `stage`: Etapa a resumir.

**Retorna:** ``StageCounts`` con muestras, fallos y críticos.

### `variants() -> tuple[str, ...]`

Variantes registradas (orden estable).

**Retorna:** Nombres únicos ordenados.

### `all\_counts(variant: str) -> dict[int, StageCounts]`

Conteos por etapa de una variante.

**Parámetros:**

- `variant`: Variante a resumir.

**Retorna:** Mapa etapa -> conteos (solo etapas con datos).
