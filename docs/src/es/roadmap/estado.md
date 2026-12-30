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

### Ciclo 11.131 - Check de API, enlaces externos y sitio mdBook

- `gen_docs_api.py --check`: compara sin escribir y devuelve exit 1 si hay
  drift (gate `docs-api` en `xtask`); `--dry-run` valida sin mutar el árbol.
- Render Griffe con parser automático: Args/Returns/Raises y métodos de clase
  aparecen en la API generada; tests + PBT; mutación del generador 62/79 (78.5 %).
- `check_docs_links.py --external`: valida URLs http(s) con HEAD→GET, timeout,
  concurrencia y fetcher inyectable; workflow semanal
  `.github/workflows/docs-external-links.yml` separado de los checks de PR.
- `scripts/build_docs_site.py`: construye mdBook ES y EN con `book.toml`
  temporal, landing `index.html` y `--dry-run`/`--json`; integrado en
  `.github/workflows/docs.yml`.
- Histórico archivado: `estado.md` conciso + `estado-historico.md`; índices
  `docs/specs/README.md` y `docs/research/README.md`; `docs/src/es/reference/README.md`
  con nota de nombres legacy.

### Ciclo 11.130 — API recursiva y barrido CRUD de docs

- `gen_docs_api.py` recorre submodules anidados con Griffe: 694 módulos,
  695 archivos API; limpieza de `.md` obsoletos; 0 enlaces rotos en 743 docs.
- 69 páginas duplicadas/obsoletas eliminadas; manual técnico reescrito
  (1825 → ~140 líneas); registry/tiers/otras y referencias al día (50 skills).

### Ciclo 11.129 — Documentación navegable y propagada

- README y hub de docs reorganizados por rol + Diátaxis; `GUIA_SWARMIND.md` y
  `SETUP.md` concisos; `CONTRIBUTING.md`/`SECURITY.md` actualizados.

### Ciclo 11.128 — Mutación `memory_rag`

- Umbral alineado 0.48 → **0.49** (baseline medido 49.08 %); tests asesinos en
  `recording.py`, `knowledge_graph.py` y `semantic_cache/core.py`.

### Ciclos 11.125–11.127 — Rendimiento, cobertura y RTK/testmon

- `swarmind run/map/test --changed`, compresor shell, RepoMap CLI, MCP
  `ast-grep`/`repomix`, `test --testmon` opt-in, RTK 1.4.0 local.
- `module_test_map`: 34 módulos pendientes cubiertos → **772/772** y baseline
  vacío.

## Pendientes honestos y deuda acotada

- **Mutación `memory_rag`**: umbral 0.49; meta 70 % no alcanzada. Población AST
  ~5555 mutantes; la corrida completa en Windows es inviable por arranque de
  pytest por mutante y timeouts que inflarían el score (requiere CI/WSL).
- **Skips de suite**: 7 skips condicionales (4 Ollama local-only, 1 ACL/chmod
  Windows, 2 contratos manuales curados); 0 xfailed. Se eliminaron 6 skips
  herméticos en 11.134.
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
