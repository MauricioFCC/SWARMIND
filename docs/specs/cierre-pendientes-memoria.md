# Spec - Cierre de pendientes de memoria harness (ciclo 11.137)

> Estado: implementada (2026-12-30).
> Dueno: `harness/memory_rag/`, `scripts/`, tests de memoria/skills/fleet.
> Research: `docs/research/frontier-2026-12-30-cierre-pendientes-memoria.md`.

## 1. Objetivo

Cerrar los 5 pendientes declarados en 11.136: activar maintenance con defaults
seguros medidos, retirar stores JSON legacy, dar bi-temporalidad a aristas del
grafo, resolver refs `FRONTIER_RESEARCH` no verificables, ejecutar campana de
mutacion y eliminar los 7 skips condicionales.

## 2. Diseno

- **Maintenance default:** `guard_from_env` activo (pass-through si no hay
  schemas; `SWARMIND_MEMORY_GUARD=0` off), `HeatPolicy()` default para
  recencia (`SWARMIND_MEMORY_HEAT=0` off) y reconciliacion cada
  `DEFAULT_RECONCILE_EVERY=500` writes (`SWARMIND_RECONCILE_EVERY=0` off).
- **Retiro:** eliminar `persistent_memory.py`, `strategic_memory.py`, sus tests
  y docs API; actualizar guias/referencias activas.
- **Bietemporal:** `KnowledgeGraph` hereda `GraphTemporalMixin`
  (`valid_from`, `valid_until`, `superseded_at`, `invalidate_edge`,
  `supersede_outgoing`, `active_view`); `KnowledgeCatalog._replace_entry`
  supersede aristas salientes previas; query/neighbors/find_path solo vigentes.
- **Refs FR:** marcar `unverified` las 15 entradas con
  `local://FRONTIER_RESEARCH/...` y reingerir (historial temporal registra la
  revision).
- **Skips:** `test_fleet_config_drift` usa flota declarada si Ollama no
  responde; `test_secure_tmpdir_mode` espia `os.chmod` (portable);
  `generate_skill_specs` fusiona digest/routing en contrato manual `atdd-spec`.
- **Mutacion:** campana scopeada de los modulos nuevos/cambiados de memoria;
  los survivors se matan con asserts o se documentan como equivalentes.

## 3. Criterios de aceptacion

- **AC-CP1:** tests de maintenance verifican guard/heat/reconcile default,
  opt-out por env y write/search funcionales.
- **AC-CP2:** `git grep` no encuentra imports/API de `persistent_memory` /
  `strategic_memory`; docs activas actualizadas; API docs regeneradas.
- **AC-CP3:** aristas nacen con `valid_from`; `invalidate_edge` y
  `supersede_outgoing` excluyen de query/neighbors/find_path y preservan
  historia; save/load conserva validez; actualizar catalogo supersede.
- **AC-CP4:** 15/15 refs `local://FRONTIER_RESEARCH/...` en estado `unverified`
  y con revision en `history`; 0 gaps.
- **AC-CP5:** campana de mutacion scopeada ejecutada con score reportado
  (1398 mutantes, 792 killed, 450 survived, 156 no_tests; score 63.8 % en
  6 modulos de memoria, > baseline 0.49).
- **AC-CP6:** `test_fleet_config_drift`, `test_pipeline_opsec_attach` y
  `test_skill_contracts` pasan con **0 skips**; suite completa con 0 skips.
- **AC-CP7:** docs reales actualizados (research, spec, CHANGELOG, roadmap,
  MEJORAS, ADR local), version `11.137.0`, gates 21/21, publish OK.

## 4. Limites honestos

- Reconciliacion/guard/heat miden sobre la copia local; el score de mutacion
  es scopeado a los modulos de memoria tocados, no la campana completa de
  25k mutantes de `memory_rag` (deuda de baseline 0.49 se mantiene).
- Las fuentes `FRONTIER_RESEARCH` siguen ausentes en esta maquina: quedan
  `unverified`, no se inventan URLs.
