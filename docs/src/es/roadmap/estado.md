# Estado del Proyecto

> Estado vigente a 2026-12-30. El registro cronológico completo de ciclos
> anteriores vive en [`estado-historico.md`](estado-historico.md) y el detalle
> incremental en [`CHANGELOG.md`](../../../../CHANGELOG.md) y
> [`docs/.MEJORAS_SWARMIND.md`](../../../.MEJORAS_SWARMIND.md).

## Estado en una vista

| Área | Estado vigente |
|---|---|
| Agentes / skills / comandos | 26 agentes, 50 skills, 9 comandos slash |
| Motor | Python 3.12+ (probado en 3.14), hexagonal por dominio, 694 módulos públicos |
| Memoria | RuscaDB local-first (vectores, FTS, grafo) + SQLite-vec + federación |
| Validación | Suite local 8.8k+ tests, PBT, mutación, gates `xtask` (21) |
| Documentación | 743 docs públicos, 0 enlaces internos rotos, 695 archivos API generados |
| Sitio HTML | mdBook ES (primario) + EN, landing en `docs/book/index.html` |
| Enlaces externos | CI programado semanal (`docs-external-links.yml`) |
| Propagación | `publish.py` → `.opencode/` al global OpenCode + verify sin drift |

## Ciclos recientes

### Ciclo 11.137 - Cierre de pendientes de memoria (maintenance, bi-temporal, retiro, skips)

- **Maintenance activo por defecto**: guard pass-through sin schemas, heat
  policy de recencia (sin evicción automática) y reconciliación SSGM cada 500
  writes; opt-out por env (`=0`). Medición local: 0 cuarentenas/duplicados/
  evictados.
- **Grafo bi-temporal**: `valid_from`/`valid_until`/`superseded_at`;
  `invalidate_edge`/`supersede_outgoing`; query/neighbors/find_path solo
  aristas vigentes; catalogo supersede aristas al actualizar.
- **Retiro legacy**: eliminados `persistent_memory.py` y `strategic_memory.py`
  (silos JSON sin uso); docs activas y API regeneradas.
- **Refs FRONTIER**: 15/15 marcadas `unverified` con revisión en historial.
- **Skips 7 → 0**: Ollama fallback a flota declarada, spy `os.chmod` y overlay
  manual en `generate_skill_specs`; **mutación scopeada** de memoria ejecutada.

### Ciclo 11.136 - Memorias de harness y provenance temporal del catálogo

- **Research SOTA**: Zep, Mem0, LongMemEval, surveys de memoria de agentes
  (2512.13564, 2606.24775, 2602.19320, 2603.07670) y OWASP ASI06; gap real:
  `retrieved_at` se perdía en metadata/export (0/127) y actualizar borraba la
  revisión previa sin historial de supersesión.
- **Provenance temporal**: metadata/export con `retrieved_at`; índice con
  `created_at`/`updated_at`/`history` (`valid_from`/`superseded_at`); refresco
  de metadata sin subir versión; CLI `history`; mixin de ciclo de vida
  (≤500 líneas). Backfill: 133/133 entradas con fecha.
- **Seed 17 → 23 fuentes** y grafo idempotente (`connect` no duplica aristas;
  central 1530 → 772). 0 gaps; 26 consultas de uso.

### Ciclo 11.135 - Auditoría de la memoria central y su configuración

- **Uso y config verificados**: `RuscaDBStore()` resuelve la base central;
  `MEMORY_ROOT`, `RUSCADB_PATH` y `VECTOR_BACKEND=ruscadb` configurados;
  `verify_swarmind_setup` **6/6** checks OK (17 colecciones, 2 con datos).
- **Catálogo saneado**: 3 gaps cerrados con 12 fuentes verificadas (seed local
  30 → 42), 127 entradas, 0 gaps; URL muerta de Misellium corregida con
  `remove`; `KNOWLEDGE_CATALOG.md` ahora se genera desde stats vivos
  (`doc --write`) y `verify --check-local` valida refs `DEV-SPACE`.
- **Backup diario activo**: tarea `SwarmindMemoryBackup` registrada y ejecutada
  (nueva copia, rotación a 5); check no fatal `memory_backup` en el doctor.
- Pendiente honesto: 15 refs `local://FRONTIER_RESEARCH/...` sin carpeta local
  en esta máquina (se reportan, no se inventan fuentes).

### Ciclo 11.134 - Auditoría de límites: fórmulas, benchmark y skips

- **Viabilidad evaluada**: fórmulas-modelo no eliminables (se blinda
  `[UNVERIFIED]`/N/2N/4N con test); `O(·)` y `N/2N/4N` comparten ahora
  `effective_doubling_ratio` entre `principle_metrics` y `check_complexity`;
  stdlib puro verificado por AST; skips **13 → 7** con tests herméticos.
- Restan 4 skips local-only Ollama, 1 ACL/chmod Windows y 2 contratos manuales
  curados; documentados sin ocultarlos.

### Ciclo 11.133 - `O(·)` como métrica universal y catálogo de fórmulas

- **`O(·)` verificado y formalizado**: `CPD` del N1 pasa a `O(·) medido ANTES
  de codear`; N2 define `O(·)` (`f(n)<=c·g(n)`), `R(N)=T(2N)/T(N)` y mapea
  fórmulas a `EDV/CPD/TST/SEG/TKN/FDE/LBM`; principios v4.3.0 (52 códigos,
  N1 4 490 ≤ 4 500 chars, presupuesto y biyección intactos).
- **Catálogo de fórmulas**: coste/ROI/Pareto, precio efectivo de tokens,
  Amdahl, Little, coverage/MS/detección binomial/Beta posterior, riesgo
  `P×I`/ALE, fiabilidad serie/paralelo, McCabe `E-N+2P` y entropía de Shannon.
- **Calculadores**: `harness/quality/principle_metrics.py` (16 funciones puras
  con validación de dominio) + `test_principle_metrics.py` (unit + PBT).
- Research `frontier-2026-12-28-principles-metrics-formulas.md`, spec
  `principles-metrics-o-formulas.md`, tests de principios actualizados.

### Ciclo 11.132 - `/frontera` adaptativo por stack, lenguaje y situación

- Plantilla `/frontera` (≤1200 chars) y skill `frontier-engineering`
  actualizadas: detectan stack/lenguaje, gates y docs reales desde `AGENTS.md`,
  README/docs, CI y manifiestos; delegan la matriz en
  `reference/project-adaptation.md`.
- Matriz de adaptación: Python, Rust, JS/TS, Go, Java/Kotlin/C#, Ruby/PHP/C/C++,
  Shell/IaC/SQL y docs-only; monorepo, legacy sin tests, tareas no
  algorítmicas y SWARMIND vs otro proyecto; anti-patrones y principios
  universales preservados.
- Tests contractuales nuevos (`test_frontier_command_adaptation.py`) y spec
  `docs/specs/frontier-command-adaptativo.md`; research con fuentes
  verificadas (OpenCode Commands, AGENTS.md, Anthropic Skills, SkillRouter,
  Diátaxis, Conventional Commits).

### Ciclos 11.125–11.131 (resumen; detalle en histórico y CHANGELOG)

- Docs/API: Griffe recursivo + gate `docs-api`, enlaces externos semanales,
  sitio mdBook, `/frontera` adaptativo, README/hubs concisos, histórico
  archivado. Rendimiento: `swarmind test --changed`/testmon, RepoMap, RTK.
  Mutación `memory_rag` 0.49 y `module_test_map` 772/772.

## Pendientes honestos y deuda acotada

- **Mutación `memory_rag`**: baseline 0.49; campana scopeada 11.137 en 6
  módulos dio **63.8 %** (1398 mutantes, 792 killed); la campana completa de
  ~25k mutantes sigue pendiente de CI/WSL por coste.
- **Skips de suite**: **0 skips**, 0 xfailed; los 7 restantes se eliminaron
  con tests herméticos en 11.137.
- **Referencias históricas**: `docs/src/es/reference/` conserva instantáneas
  con menciones legacy (`LanceVectorStore`, LanceDB como import) documentadas
  en su README; el runtime usa RuscaDB.
- **Docs API**: las menciones a clases legacy en docstrings de adaptadores se
  generan tal cual desde el código; la fachada y guías usan RuscaDB.
- **Enlaces externos**: la validación es semanal y no bloquea PR por
  flakiness de red; los enlaces internos sí bloquean en `xtask`.

## Referencias

- [Histórico completo de ciclos](estado-historico.md)
- [Documentación y guías](../README.md)
- [Manual técnico](../technical/manual-tecnico.md)
- [API generada](../api/README.md)
- [Specs](../../../specs/README.md) · [Research](../../../research/README.md)
