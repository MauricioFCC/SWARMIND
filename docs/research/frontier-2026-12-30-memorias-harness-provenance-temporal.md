# Research - Memorias de harness y provenance temporal del catalogo (ciclo 11.136)

- Fecha: 2026-12-30
- Tarea explicita: investigar web las memorias de harness, evaluar si la
  memoria de SWARMIND requiere mejoras pertinentes y aplicarlas (mejora,
  refactor, retiro y acciones de frontera).
- Fuentes verificadas con peticion HTTP real (2026-12-30, HTTP 200):
  - [Zep: A Temporal Knowledge Graph Architecture for Agent Memory](https://arxiv.org/abs/2501.13956):
    grafo de conocimiento temporal; validez temporal y *supersession* de hechos.
  - [Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory](https://arxiv.org/abs/2504.19413):
    extraccion, consolidacion y retrieval dinamico de memoria multi-sesion.
  - [LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory](https://arxiv.org/abs/2410.10813):
    5 habilidades (extraccion, multi-sesion, temporal, **knowledge updates**,
    abstencion); recomienda descomposicion por sesion y expansion temporal.
  - [Memory in the Age of AI Agents](https://arxiv.org/abs/2512.13564):
    taxonomia formas/funciones/dinamica; el campo esta fragmentado y la
    memoria es un ciclo de vida (no un store).
  - [Are We Ready For An Agent-Native Memory System?](https://arxiv.org/abs/2606.24775):
    descompone memoria en representacion/storage, extraccion, retrieval/routing
    y **maintenance**; no hay arquitectura dominante y la maintenance localizada
    es mas costo-eficiente que la reorganizacion global.
  - [Anatomy of Agentic Memory](https://arxiv.org/abs/2602.19320): taxonomia y
    analisis empirico de limites de evaluacion.
  - [Memory for Autonomous LLM Agents](https://arxiv.org/abs/2603.07670):
    mecanismos, evaluacion y fronteras; brecha entre recall pasivo y memoria
    relevante para decisiones.
  - [OWASP ASI06: Memory & Context Poisoning](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning):
    la memoria persistente es superficie de ataque.
  - Repos de referencia (HTTP 200): [getzep/graphiti](https://github.com/getzep/graphiti),
    [letta-ai/letta](https://github.com/letta-ai/letta),
    [mem0ai/mem0](https://github.com/mem0ai/mem0).
- `[UNVERIFIED]`: no se abrio el PDF de LongMemEval ICLR ni papers sin URL
  directa del survey; solo se usa el abstract de arXiv leido via HTTP.

## 1. Hipotesis

- **H1 (base solida, no reescribir motor):** SWARMIND ya tiene mas piezas que
  la mayoria de harness: RuscaDB hibrido+FTS+grafo, catalogo con feedback y
  gaps, guard/reconciliation/heat/dreaming, trust tiers y doctor. **Decision:
  no reemplazar el motor (IDP/SMP1); cerrar huecos de datos y trazabilidad.**
- **H2 (provenance temporal ausente):** el modelo `CatalogEntry` y todos los
  seeds tienen `retrieved_at` (127/127), pero `entry_metadata()` lo omite
  (`knowledge_catalog_types.py:237-253`) y `export()` solo serializa metadata
  (`knowledge_catalog.py:411-423`): **0/127** entradas del catalogo central lo
  conservan. Ademas `_index_one` borra la fila previa al actualizar
  (`knowledge_catalog.py:217-219`) y el indice solo guarda `version`; se pierde
  el historial de supersesion (`valid_from`/`superseded_at`) que usan Zep y
  LongMemEval (knowledge updates). **Adaptacion:** metadata+export con
  `retrieved_at`; historial de revisiones en el indice; refresco de metadata
  sin subir version; CLI `history`.
- **H3 (maintenance opt-in, no destructivo por defecto):** `memory_guard`,
  `reconcile` y `heat_policy` estan implementados pero opt-in (env/constructor);
  activarlos por defecto en datos reales puede cuarentenar/evictar conocimiento
  legitimo. La frontier pide maintenance localizada; se mantiene opt-in y se
  añade auditoria temporal consultable, sin borrar conocimiento.
- **H4 (retiro de memorias JSON legacy):** `persistent_memory.py` y
  `strategic_memory.py` son stores JSON locales no importados por produccion
  (solo modulo + tests + docs). Siguen siendo API documentada y sus tests
  cubren utilidades de olvido; **decision: no eliminarlos en este ciclo**
  (rompe API/docs sin medicion; se deja como candidato de retiro con motivo).

## 2. Gap analysis (IDP)

| Capacidad | Evidencia | Estado |
|---|---|---|
| Retrieval hibrido+grafo | `search` RRF + expansion 1-hop; catalogo 127 entradas | OK |
| Ciclo de vida del catalogo | usage jsonl, gaps 0, doc derivado y refs | OK (11.135) |
| Provenance temporal | 0/127 entradas con `retrieved_at`; export lo omite | **Gap H2** |
| Knowledge updates/supersession | update borra fila previa; sin `history`/`valid_from` | **Gap H2** |
| Maintenance/poisoning | guard/reconcile/heat opt-in; reconciliacion en store | OK opt-in |
| Memorias JSON legacy | `persistent_memory`/`strategic_memory` sin uso en produccion | Candidato retiro (H4) |

## 3. Diseno

- **`knowledge_catalog_types.entry_metadata`**: añade `retrieved_at` (string,
  puede ser vacio) para que viaje con el vector y con `export()`.
- **`KnowledgeCatalog._index_one`**: tres caminos:
  1. `skipped`: mismo `content_hash` y misma metadata.
  2. `refreshed`: mismo hash, metadata distinta (p.ej. `retrieved_at` nuevo) ->
     reemplaza fila conservando version/history y actualiza `updated_at`
     (`O(1)` sobre el indice + 1 fila).
  3. `updated`: hash distinto -> guarda snapshot previo en `history`
     (`version`, `content_hash`, `title`, `url`, `status`, `retrieved_at`,
     `valid_from`, `superseded_at`), conserva `created_at`, incrementa
     `version` y `updated_at`.
- **Indice**: cada entrada gana `created_at`, `updated_at` y `history` (lista
  append-only); compatible con indices previos (defaults vacios).
- **`temporal_record(catalog_id)`** y CLI `history <catalog_id>`: exponen
  version, timestamps y revisiones; `O(1)` sobre indice.
- **Datos**: añadir los papers SOTA verificados al seed publico, reingerir
  seeds para refrescar `retrieved_at` en todo el catalogo y verificar 0 gaps.
- Sin formulas nuevas (`O(·)` no aplica: es trazabilidad O(1)/O(R) sobre indice).

## 4. Resultado (despues)

- Catalogo central: **133 entradas** (127 + 6 papers SOTA), grafo 523 nodos /
  772 aristas (deduplicadas por `(source,target,relation)`), **133/133**
  entradas con `retrieved_at` en metadata (antes 0/127), 0 gaps; uso 26
  consultas (22 `useful`, 4 `missing` historicos).
- Ingesta de los 5 seeds: 6 `inserted` + 127 `refreshed` sin subir version;
  tests unit+PBT de provenance/historial; `history` CLI operativo; doc
  regenerado con `doc --write`.
- Corregido de paso: `KnowledgeGraph.connect` ahora es idempotente por
  `(source,target,relation)` (antes duplicaba aristas al reindexar).
- No aplicado: retiro de `persistent_memory.py`/`strategic_memory.py` (H4,
  API/docs vigentes) y activacion por defecto de guard/reconcile/heat (H3).
