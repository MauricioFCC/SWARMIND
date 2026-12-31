# Research - Auditoria de la memoria central y su configuracion (ciclo 11.135)

- Fecha: 2026-12-30
- Tarea: revisar el estado de `$MEMORY_ROOT` (`Documents/Memory_Proyects`) y
  toda la configuracion pertinente para confirmar si se usa correctamente.
- Fuentes verificadas con peticion HTTP real (2026-12-30):
  - [The Twelve-Factor App - Config](https://12factor.net/config) (HTTP 200):
    la configuracion vive en el entorno, no en el codigo.
  - [Goodhart's law](https://en.wikipedia.org/wiki/Goodhart%27s_law) (HTTP 200):
    cuando una medida se vuelve objetivo, deja de ser una buena medida; una
    copia manual de estadisticas deriva de la fuente real.
  - [schtasks create](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/schtasks-create)
    (HTTP 200): sintaxis y semantica de tareas programadas en Windows.
  - [Diataxis](https://diataxis.fr/) (HTTP 200): documentacion derivada de la
    fuente unica de verdad para evitar drift.
- Fuentes internas leidas: `harness/memory_rag/memory_config.py`,
  `harness/memory_rag/ruscadb_store_core.py`, `scripts/backup_memory.py`,
  `scripts/knowledge_catalog.py`, `scripts/verify_swarmind_setup.py`,
  `docs/specs/knowledge-catalog.md`, `$MEMORY_ROOT/.swarmind_config.json`,
  `$MEMORY_ROOT/data/knowledge/local_sources.seed.json`.
- `[UNVERIFIED]`: `https://doi.org/10.2139/ssrn.2460551` devolvio HTTP 403;
  no se usa como fuente del seed ni de este research (se usa en su lugar el
  PDF del autor verificado con HTTP 200).

## 1. Hipotesis

- **H1 (uso de la memoria central):** el harness resuelve la base central
  (no la local `harness/db/ruscadb.db`) via entorno + `.swarmind_config.json`.
  Evidencia: `RuscaDBStore()` resuelve
  `C:\...\Memory_Proyects\data\ruscadb.db`; `verify_swarmind_setup.py` da
  5/5 checks OK (17 colecciones, 2 con datos, version global 11.134.0);
  `MEMORY_ROOT`, `RUSCADB_PATH`, `VECTOR_BACKEND=ruscadb` existen en entorno
  de usuario; `.env` (ignorado por git) define `VECTOR_BACKEND`,
  `RUSCADB_PATH`, `MEMORY_BACKEND`.
- **H2 (salud del catalogo de conocimiento):** el ciclo MEM se ejecuta pero
  deja deriva: 115 entradas vivas frente a 104 en `KNOWLEDGE_CATALOG.md`;
  20 feedbacks (16 `useful`, 4 `missing`) con **3 gaps abiertos** cuyas
  fuentes no se añadieron al seed local; 1 URL local muerta por renombre en
  Misellium. **Adaptacion:** cerrar los gaps con fuentes verificadas, validar
  refs `local://DEV-SPACE` en `verify`, regenerar el doc desde stats vivos.
- **H3 (respaldos):** la config declara backup diario (24 h, `keep=5`) pero
  la tarea programada `SwarmindMemoryBackup` NO existe en Task Scheduler; los
  5 backups existentes coinciden con commits (18, 22, 23, 28 y 30 dic; huecos
  de hasta 5 dias). Los backups son restaurables (se abrio una copia y expone
  las 17 colecciones). **Adaptacion:** registrar la tarea, probar su
  ejecucion y añadir un check no fatal de salud de backup al doctor.
- **H4 (ciclo de vida de fuentes obsoletas):** al cambiar la URL de una
  entrada su `catalog_id` deriva de la URL; no existe API de borrado, por lo
  que actualizar el seed dejaria una fila huerfana en RuscaDB/indice/grafo.
  **Adaptacion:** añadir `KnowledgeCatalog.remove()` + `KnowledgeGraph.remove_node()`
  y CLI `remove`, antes de corregir la URL muerta.

## 2. Gap analysis (antes)

| Hallazgo | Evidencia | Riesgo |
|---|---|---|
| `KNOWLEDGE_CATALOG.md` obsoleto | doc: 104 entradas / 6 usos / 0 gaps vs stats: 115 / 20 / 3 | Decisiones con datos falsos (Goodhart) |
| 3 gaps abiertos | `knowledge_catalog.py gaps` (NT8 ATM, libreria quant, limites formulas) | Conocimiento faltante no incorporado |
| 1 URL local muerta | `local://DEV-SPACE/Misellium-Edge-AI/docs/agent_communication_ruscadb.md` no existe; real: `docs/operacion/agent-communication-rusadb.md` | Fuente irrecuperable |
| 15 refs `FRONTIER_RESEARCH` sin carpeta local | carpeta ausente en `Documents`, `DEV-SPACE` y home | No verificable en esta maquina; se reporta |
| Backup diario no programado | `schtasks /query /tn SwarmindMemoryBackup` no existe | Perdida de datos entre commits |
| `verify` no detecta refs locales muertas | `verify` solo valida schema | Regresion silenciosa del seed |
| `harness/db/ruscadb.db` legado | 81 KB, ultima escritura 30-nov, no versionado | Residual; no se usa por precedencia de config |

## 3. Diseno

- **Doc derivado:** `harness/memory_rag/knowledge_catalog_doc.py` con
  `render_catalog_markdown(stats, usage) -> str` puro y determinista; CLI
  `knowledge_catalog.py doc [--write]` escribe `<MEMORY_ROOT>/KNOWLEDGE_CATALOG.md`.
  `O(E log E)` por ordenar claves; sin dependencias externas.
- **Refs locales:** `harness/memory_rag/knowledge_catalog_refs.py` con
  `missing_local_refs(urls, dev_space_root)`; `verify --check-local` falla
  (exit 1) si una ref `local://DEV-SPACE/...` no existe o escapa del root;
  otras refs `local://` se reportan como no verificables. `O(R)`.
- **Ciclo de vida:** `KnowledgeCatalog.remove(catalog_id)` borra fila del
  store, indice y nodo/aristas del grafo; CLI `remove <catalog_id>`.
- **Doctor:** `verify_swarmind_setup.check_memory_backup(memory_root)` no
  fatal: OK si backup deshabilitado o ultimo backup <= `2 * interval_hours`;
  warning si habilitado sin copias o vencido.
- **Datos (`$MEMORY_ROOT`):** corregir URL muerta, añadir fuentes verificadas
  a `local_sources.seed.json` para los 3 gaps, ingerir, registrar `useful`
  con la misma query (cierra gap), regenerar doc; registrar tarea Windows y
  ejecutarla.
- **TDD:** unit tests de render/missing refs/remove/remove_node/backup check;
  rojo antes de implementar, verde despues; gates `xtask` y suite completa.

## 4. Resultado (despues)

- Catalogo central: **127 entradas** (antes 115), grafo 503 nodos / 747
  aristas, **25 feedback** (21 `useful`, 4 `missing` historicos) y **0 gaps
  abiertos** (antes 3). `local_sources.seed.json`: 30 -> 42 entradas.
- `KNOWLEDGE_CATALOG.md` regenerado por `doc --write` (51 lineas) con conteos
  iguales a `stats()`; ya no hay copia manual que derive.
- Tarea `SwarmindMemoryBackup` registrada (diaria 02:00) y ejecutada: nuevo
  backup `ruscadb_20261230_202506`, rotacion a 5; check `memory_backup` del
  doctor en verde; `verify_swarmind_setup.py` 6/6 checks OK.
- `verify --check-local` valida el seed local (42/42 refs `DEV-SPACE` OK).
- Pendiente honesto: 15 refs `local://FRONTIER_RESEARCH/...` siguen sin poder
  verificarse porque la carpeta no existe en esta maquina.
