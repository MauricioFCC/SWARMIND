# Frontier Research — memoria central, RuscaDB y validación de versión (2026-11-30)

- **Entrada:** tarea explícita del usuario (verificar memoria de opencode,
  aprovechamiento de RuscaDB, frontera del harness y validación de versión).
- **Skill:** `frontier-engineering` (load → research → design → spec → TDD →
  docs).
- **Dueño:** `harness/memory_rag/` + `scripts/verify_swarmind_setup.py`.

## 1. Verificación empírica (punto de partida)

Todo lo siguiente se ejecutó en esta máquina antes de proponer cambios; las
rutas se expresan de forma portable.

| Qué se verificó | Evidencia | Resultado |
|---|---|---|
| Memoria central | `MemoryConfig()` → `lancedb_path` bajo `<memoria>/data/lancedb`, `ruscadb_path` bajo `<memoria>/data/ruscadb.db` | OK **con** `MEMORY_ROOT`/`RUSCADB_PATH` en el entorno |
| Memoria central **sin** env | subproceso sin `MEMORY_ROOT`/`RUSCADB_PATH`: `ruscadb_path=""` → `RuscaDBStore()` abre `<repo>/harness/db/ruscadb.db` | **DEFECTO**: split silencioso de la SSOT |
| Config canónica | `.swarmind_config.json` contiene `memory_root` y `ruscadb_path` | Existe, pero `MemoryConfig` solo usa `memory_root` |
| Salud | `verify_swarmind_setup.py` | OK: 17 colecciones, 2 con datos de valor |
| Catálogo | `knowledge_catalog.py search` | Devuelve entradas reales (híbrido) |
| DLL RuscaDB | `probe()` | 19/21 símbolos, 21/22 features; faltan `ruscadb_prepare`/`ruscadb_execute_prepared` |
| Cifrado | `RuscaDBStore.open_encrypted_store(tmp, pass)` | **DEFECTO**: `AttributeError: _index_governance` |
| Guard de memoria | `MemoryGuard` + `_apply_write_gate` | Implementados; **ninguna ruta de producción inyecta el guard** |
| Versión repo | `self_update.py --check` / `--audit` | `up_to_date`, `local=remote=11.101.0`, `audit: OK` |
| Versión global | `.swarmind/install.json` + `--check --repo <global>` | Sello `aad6e61` == remoto; OK |
| Gate de versión | `test_version_alignment.py` | 3 passed (pyproject == CHANGELOG, no placeholder) |

Conclusión de la verificación: opencode **hoy** usa la memoria central porque el
entorno define `MEMORY_ROOT` y `RUSCADB_PATH`; el código no garantiza ese
contrato por sí mismo. Dos capacidades del motor (cifrado y gobierno de
escritura) están implementadas pero no aplicadas.

## 2. Estado del arte (2026) y qué cambia una decisión

| # | Fuente | Concepto | Implicación para SWARMIND |
|---|---|---|---|
| S1 | OWASP GenAI, *Top 10 for Agentic Applications 2026* — ASI06 "Memory & Context Poisoning" (https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning, verificado) | La memoria persistente es superficie de ataque: RAG/embeddings envenenados, contexto compartido reutilizado | El write gate debe aplicarse donde los agentes escriben, no quedar como clase sin uso |
| S2 | OWASP, *Cryptographic Storage Cheat Sheet* (verificado) | AEAD + KDF con parámetros calibrados; claves nunca en el repo | El cifrado nativo (Argon2id + AEAD) es correcto; su gestión de passphrase debe ser opt-in y explícita |
| S3 | Zep, *A Temporal Knowledge Graph Architecture for Agent Memory* — arXiv:2501.13956 (verificado) | Grafos bi-temporales: validez de un hecho (`válido desde/hasta`) y *supersession* | Gap real: `trust_tier`/`heat_policy` no modelan validez temporal; migración costosa |
| S4 | *LongMemEval* — arXiv:2410.10813 (verificado) | Benchmark de memoria a largo plazo con preguntas temporales | Sin un benchmark equivalente no se puede justificar una reescritura del esquema |
| S5 | The Update Framework, *Security* (https://theupdateframework.io/docs/security/, verificado) | Propiedades de update seguro: conocer la última versión, integridad y **no degradar** | SWARMIND ya implementa ff-only + piso monotónico con journal; falta verificar paridad repo↔instalación global |
| S6 | FR-0010 (ciclo 11.101) | EGM + Binnacle: gates deterministas antes del juez | Se mantiene; este ciclo no lo reimplementa |

## 3. Hipótesis

Criterios: precisión de la mejora, coste (tokens/latencia/espacio),
escalabilidad, robustez y reproducibilidad.

| H | Hipótesis | Precisión | Coste | Escala | Robustez | Reproducible | Veredicto |
|---|---|---|---|---|---|---|---|
| H1 | Aplicar el write gate (ASI06) como **opt-in** por entorno, con esquemas declarativos y *pass-through* para colecciones no gobernadas | Alta: bloquea campos no permitidos y etiqueta cuarentena | O(campos) por escritura; 0 si está apagado | O(1) por colección | Alta: falla cerrado solo donde hay esquema | Sí: JSON + env | **Aceptada** |
| H2 | Resolver `ruscadb_path` desde `.swarmind_config.json` (misma prioridad que LanceDB) | Alta: elimina split silencioso | 2 lecturas por proceso | O(1) | Alta | Sí | **Aceptada** |
| H3 | Cifrado at-rest **por defecto** de la memoria central | Alta en confidencialidad | Migración completa + gestión de passphrase + pérdida si se olvida | Media | Media (riesgo operativo) | Sí | **Rechazada**: opt-in testeado en su lugar |
| H4 | Validez temporal (bi-temporal) de hechos al estilo Zep | Alta en preguntas temporales | Esquema nuevo, migración, retrieval con ventanas | Media | Media | Difícil sin benchmark | **Aplazada**: requiere LongMemEval propio |
| H5 | Gate de paridad de versión repo↔instalación global | Alta: detecta harness global obsoleto (opencode carga la copia) | O(1) | O(1) | Alta | Sí | **Aceptada** |
| H6 | RuscaDB como único backend (retirar LanceDB del runtime) | Alta: un SSOT, sin dependencia opcional de 100 MB | 0 en latencia; −1 motor | O(1) por selección | Alta: fail-closed | Sí | **Aceptada** |

## 4. Gap analysis (IDP)

| Capacidad | Dónde vive | Estado real | Gap |
|---|---|---|---|
| Resolución de memoria | `memory_config.py` | LanceDB resuelto desde config; RuscaDB solo por env | H2 |
| Cifrado | `ruscadb.py::open_encrypted` + `ruscadb_store.open_encrypted_store` | ABI disponible; factory rota (`AttributeError`) y sin tests | Reparar + test |
| Gobierno de escritura | `memory_guard.py` + `_apply_write_gate` | Implementado, nunca inyectado | H1 |
| Anti-downgrade | `self_update/` (core + install + journal) | Funcional y testeado (76 tests) | Verificar paridad global (H5) |
| Benchmarks de memoria | `harness/benchmarks/` | Cache/retrieval, no LongMemEval | H4 aplazada |
| Health-check | `verify_swarmind_setup.py` | docstring anuncia `--dry-run` inexistente; acepta `.lance` como memoria | Implementar flag + paridad |
| Selección de backend | `vector_store_factory.py` | LRU de 3 backends (RuscaDB, LanceDB, memory) | H6 |
| Escritura masiva | `ruscadb_store.insert` | ~n²: 200 filas 8.2 s, 300 filas 12.7 s, 1 000 filas 216 s | Spec upstream SPEC-0212 |
| Query KNN | `ruscadb_store.search` | `json.dumps` emitía `1e-05`; el parser RQL lo rechazaba y `search` devolvía `[]` | Corregido en este ciclo |

### 4.1 Medición del camino de escritura (2026-11-30)

| N filas (64-384 dims) | RuscaDB `insert` | LanceDB persistente |
|---|---|---|
| 200 | 8.2 s | — |
| 300 | 12.7 s | — |
| 1 000 | 216.3 s | 0.11 s |

El pool no es la causa (64 marcos: 12.7 s; 2 048 marcos: 11.9 s con N=300):
el coste crece con el tamaño de la tabla porque cada `insert_record` paga
mantenimiento de índices y su propia entrada de WAL. Se documenta como
**SPEC-0212 (bulk write path)** en el repo RuscaDB, con AC de linealidad
`t(2N)/t(N) ≤ 2.5`.

## 5. Diseño (resumen y complejidad)

- **Resolución de rutas** (`MemoryConfig.__post_init__`): prioridad
  `arg/env` → `.swarmind_config.json:ruscadb_path` → `memory_root/data/ruscadb.db`
  → `""` (legacy repo-local). Tiempo `O(1)` con 2 lecturas de archivo (una vez
  por proceso, cacheado por `get_memory_config`). Antes: `0` lecturas pero con
  resultado incorrecto sin env.
- **Cifrado**: separar la inicialización de estado del `open` del handle
  (`_init_paths/_init_governance/_init_tuning/_init_telemetry`), y que
  `open_encrypted_store` reutilice esa inicialización + `ruscadb_open_encrypted`.
  Complejidad de apertura `O(1)` (misma que hoy) y cero duplicación de estado.
- **Write gate opt-in**: `MemoryGuard(schemas, allow_unknown=True)` +
  `guard_from_env()`; el store inyecta el guard si `SWARMIND_MEMORY_GUARD=1`.
  Coste por escritura `O(campos)` con `campos` pequeño; sin env, `O(1)`.
- **Paridad de versión**: check de salud `O(1)` que compara `pyproject.toml`
  con `.swarmind/install.json` (si el repo no está disponible, se omite).

## 6. Fuentes

Verificadas el 2026-11-30 (fetch/lectura directa):

- https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning
- https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
- https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html
- https://arxiv.org/abs/2501.13956
- https://arxiv.org/abs/2410.10813
- https://theupdateframework.io/docs/security/
- https://www.sqlite.org/lang_transaction.html
- https://www.postgresql.org/docs/current/runtime-config-wal.html
- https://duckdb.org/docs/stable/sql/statements/insert

`[UNVERIFIED]` (mencionados en el agregado FR-0010, sin abrir el original):
reporte de Claude Code sobre coste de equipos de agentes (~7× tokens) y JevEval.

`[UNVERIFIED: sin benchmark propio]` «RuscaDB es más eficiente»: la medición de
este ciclo muestra que es **más rápida en búsqueda** (1.0 ms vs 11.5 ms p50) pero
**mucho más lenta en inserción masiva** (216 s vs 0.11 s para 1 000 filas). La
conveniencia (un solo motor, multi-modelo, sin dependencia extra) está medida;
la eficiencia global depende de cerrar SPEC-0212.
