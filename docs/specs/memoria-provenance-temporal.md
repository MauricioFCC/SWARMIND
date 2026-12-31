# Spec - Provenance temporal e historial de actualizaciones del catalogo

> Estado: implementada (2026-12-30, ciclo 11.136).
> Dueño: `harness/memory_rag/knowledge_catalog*.py`,
> `scripts/knowledge_catalog.py`, `docs/knowledge/catalog.seed.json`.
> Research: `docs/research/frontier-2026-12-30-memorias-harness-provenance-temporal.md`.

## 1. Objetivo

Cerrar el gap de provenance temporal de la memoria semantica SWARMIND
identificado frente a la frontera (Zep, LongMemEval knowledge updates,
agent-native memory systems): conservar `retrieved_at`, registrar supersesion
e historial de revisiones y exponerlo para auditoria, sin reescribir el motor
RuscaDB ni activar maintenance destructivo por defecto.

## 2. Diseño

- `entry_metadata()` incluye `retrieved_at`; `export()` lo conserva.
- `_index_one()` distingue:
  - `skipped`: mismo `content_hash` y misma metadata.
  - `refreshed`: mismo `content_hash`, metadata distinta -> reemplaza fila,
    conserva `version`/`history`, actualiza `updated_at`.
  - `updated`: `content_hash` distinto -> `history` añade revision previa
    (`version`, `content_hash`, `title`, `url`, `status`, `retrieved_at`,
    `valid_from`, `superseded_at`); `version+1`, `created_at` preservado,
    `updated_at` nuevo.
- Indice compatible hacia atras: `created_at`/`updated_at`/`history` con
  defaults; JSON sigue version 1.
- `temporal_record(catalog_id) -> dict | None`; CLI `history <catalog_id>`
  (exit 0 encontrado, 1 ausente).
- Seed publico: añadir papers SOTA verificados (Mem0, LongMemEval, survey
  2512.13564, 2606.24775, 2602.19320, 2603.07670) y reingerir para backfill
  de `retrieved_at`; `doc --write` refresca `KNOWLEDGE_CATALOG.md`.

## 3. Criterios de aceptacion

- **AC-MT1:** metadata y export incluyen `retrieved_at`; seed sin fecha
  preserva `""`.
- **AC-MT2:** actualizar contenido conserva revision previa en `history` con
  `valid_from`/`superseded_at`, sube `version`, preserva `created_at`;
  reingerir igual -> `skipped`; cambiar solo `retrieved_at` -> `refreshed`
  sin subir version ni añadir history.
- **AC-MT3:** `temporal_record` y `history` CLI devuelven version/timestamps/
  revisiones; id inexistente -> `None`/exit 1; indice previo sin campos
  carga sin error.
- **AC-MT4:** catalogo central: 100 % entradas con `retrieved_at`, 0 gaps,
  seeds SOTA ingeridos, doc regenerado; tests unit/PBT y gates verdes.
- **AC-MT5:** docs reales actualizados (research, spec, CHANGELOG, roadmap,
  MEJORAS, ADR local, docs/knowledge/README), version `11.136.0`, publish OK.

## 4. No aplicado y limites

- No se activa maintenance destructivo por defecto (guard/reconcile/heat
  siguen opt-in) para no cuarentenar/evictar conocimiento legitimo (H3).
- `persistent_memory.py` y `strategic_memory.py` (JSON legacy con tests y
  docs) no se eliminan: retiro queda como candidato documentado (H4).
- La validez temporal cubre entradas del catalogo (metadata+historial); no se
  añade bi-temporalidad a aristas del grafo ni a filas arbitrarias de RuscaDB.
