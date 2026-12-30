# Spec - Auditoria y mantenimiento de la memoria central (ciclo 11.135)

> Estado: implementada (2026-12-30).
> Dueño: `harness/memory_rag/knowledge_catalog*.py`,
> `harness/memory_rag/knowledge_graph.py`, `scripts/knowledge_catalog.py`,
> `scripts/verify_swarmind_setup.py`, `$MEMORY_ROOT` (datos).
> Research: `docs/research/frontier-2026-12-30-auditoria-memoria-central.md`.

## 1. Objetivo

Verificar que `$MEMORY_ROOT` (`Memory_Proyects`) y su configuracion se usan
correctamente, corregir la deriva detectada (doc obsoleto, gaps abiertos,
URL local muerta, backup programado ausente) y dejar contratos testeables que
impidan la regresion.

## 2. Diseno

- `knowledge_catalog_doc.render_catalog_markdown(stats, usage)`: Markdown
  determinista con conteos vivos (entradas, kinds, estados, grafo, uso,
  gaps); CLI `knowledge_catalog.py doc [--write]` lo escribe en
  `<MEMORY_ROOT>/KNOWLEDGE_CATALOG.md`.
- `knowledge_catalog_refs.missing_local_refs(urls, dev_space_root)`: detecta
  refs `local://DEV-SPACE/...` inexistentes o fuera del root; CLI
  `verify <seed> --check-local` (root via `DEV_SPACE_ROOT` o
  `<home>/Documents/DEV-SPACE`).
- `KnowledgeCatalog.remove(catalog_id)` + `KnowledgeGraph.remove_node(node_id)`
  + CLI `remove <catalog_id>`: elimina fila, indice y nodo/aristas sin
  huerfanos.
- `verify_swarmind_setup.check_memory_backup(memory_root)`: check no fatal
  (`fatal: False`) con `backups`, `age_hours`, `enabled`; warning si el
  backup habilitado falta o supera `2 * backup_interval_hours`.
- Datos: `local_sources.seed.json` sin URL muerta y con fuentes verificadas
  para los 3 gaps; `ingest` + `feedback useful` cierran gaps; `doc --write`
  refresca `KNOWLEDGE_CATALOG.md`; tarea `SwarmindMemoryBackup` registrada.

## 3. Criterios de aceptacion

- **AC-MC1:** `render_catalog_markdown` incluye total, kinds, estados, nodos,
  aristas, uso, gaps y ciclo MEM; `doc --write` escribe el archivo desde
  stats y uso vivos.
- **AC-MC2:** `missing_local_refs` detecta `local://DEV-SPACE/...` ausente y
  traversal; ignora otras `local://`; `verify --check-local` sale 1 con hueco
  y 0 con ref valida.
- **AC-MC3:** `remove` borra fila+indice+nodo de grafo; devuelve False si no
  existe; CLI `remove` refleja resultado.
- **AC-MC4:** `check_memory_backup` OK con backup reciente o deshabilitado;
  warning no fatal si falta o esta vencido; `run_checks` lo incluye.
- **AC-MC5:** `$MEMORY_ROOT`: 0 gaps abiertos, URL Misellium corregida y sin
  entrada huerfana, doc con conteos iguales a `stats`, backup programado
  registrado y ejecutado.
- **AC-MC6:** docs reales actualizados (research, spec, CHANGELOG, roadmap,
  MEJORAS, ADR local, docs/knowledge/README.md, spec knowledge-catalog);
  version `11.135.0`; gates 21/21, suite completa y publish OK.

## 4. No aplicado / limites

- No se puede verificar el contenido de `FRONTIER_RESEARCH` (carpeta ausente
  en esta maquina): 15 refs `local://FRONTIER_RESEARCH/...` quedan reportadas,
  no se inventan fuentes ni se borran entradas.
- El backup sigue dependiendo del Task Scheduler del SO; el doctor solo avisa
  (no falla) para no romper CI/Linux sin tarea programada.
