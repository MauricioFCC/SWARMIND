# Frontier Research — Retrospectiva, inventario y optimización de SWARMIND

> Fecha: 2026-12-22 · Ciclo: 11.116 · Rama: `feat/metodologia-v4-fdd`
> Tarea: inventario y análisis retrospectivo del repositorio; identificar lo
> no optimizado y generar las specs de mejora; implementar con TDD la(s)
> mejora(s) prioritaria(s) de bajo riesgo y alto impacto.
> Spec asociada: `docs/specs/retrospective-improvement-suite.md` (SP-13…SP-22).

## 0. Manifest de carga (fase Load · IDP)

| Fuente | Uso en este ciclo |
|---|---|
| `AGENTS.md` + `.opencode/core/base_principles.md` | Reglas RSF/IDP/ERR/ARQ/DOC/TST/FRS/VER/GATE/FRC; F5 ≤30 líneas por función. |
| `.opencode/skills/frontier-engineering/` | SSOT del ciclo Load→Research→Design→Spec→TDD→Docs. |
| `scripts/knowledge_catalog.py search "retrospectiva deuda tecnica..."` | Catálogo consultado (entry `technique:dev-space-swarmind-scripts-xtask-py`: xtask como política única de gates y trinquetes). |
| `docs/specs/harness-evidence-suite.md` + `docs/research/frontier-2026-12-18-harness-evidence.md` | Ciclo 11.114 cerrado: SP-02…SP-12 implementadas; punto de partida sin deuda pendiente de ese bloque. |
| `docs/src/es/roadmap/estado.md`, `CHANGELOG.md`, `docs/.MEJORAS_SWARMIND.md` | Estado de cierre 11.114.0; formato de cierre de ciclo. |
| `scripts/xtask.py` y `harness/tests/test_xtask.py` | Política única de gates: 16 entradas tras este ciclo (antes 15) con `tests` separado; `ratchet` = decrease-only. |
| `scripts/check_ruff_ratchet.py`, `scripts/check_architecture.py`, `scripts/audit_pep649.py` | Patrón de trinquete versionado: baseline en `scripts/*_baseline.json`, fallo solo si sube. |
| `harness/quality/review_rules.py`, `scripts/cli_audit.py`, `scripts/quality_audit.py`, `scripts/audit_docstrings.py`, `scripts/harness_health.py` | Inventario estático y de salud. |
| `docs/architecture_contracts.toml` (en `scripts/`) | Contratos declarativos (domain puro, common sin orquestación, kernel agnóstico). |

**IDP**: antes de implementar se verificó que no existía un gate AST de
excepciones silenciosas (solo `phase1_bugs._scan_silent_except`, regex
limitada a `except: pass`), ni helpers canónicos de entorno en
`harness/common.py` (había 9 copias de `_env_int`/`_env_float` repartidas en
5 módulos).

## 1. Inventario cuantitativo (2026-12-22)

| Métrica | Valor |
|---|---|
| Versión (`pyproject.toml`) | `11.114.0` · requiere Python ≥3.12 (runtime local 3.14) |
| Archivos Python en `harness/` | 1112 `.py` · 248 155 líneas |
| Módulos no-test en `harness/` | 678 · 141 368 líneas |
| Tests en `harness/tests/` | 429 archivos |
| Scripts en `scripts/` | 70 `.py` · 18 490 líneas |
| Skills (`.opencode/skills/`) | 50 skills · 351 archivos (SKILL.md + SKILL.min.md + registry) |
| Agentes (`.opencode/agents/`) | 56 archivos / 26 agentes declarados |
| Specs / research | 81 specs · 28 research (antes de este ciclo) |
| Archivos trackeados por git | 2050 (2 binarios nativos intencionales de RuscaDB) |
| Suite `pytest harness/tests -q` | ~8455 tests · ~10 min secuencial; `fail_under = 62` |
| Gates `xtask check --skip tests` | 15/15 PASS al inicio (3 min aprox.) |
| Salud (`harness_health.py`) | `verdict: degraded` con `token_hit_rate=0.00`, `skills_total=0`, `consistency_score=1.00` |
| `mypy harness --exclude harness/tests` (informativo) | **1447 errores en 276 archivos** (de 677); con tests: 5496 en 557 archivos |
| `mypy -p harness.kernel -p harness.domain` | Success (7 archivos fuente) |
| `check_architecture --gate --ratchet` | 0 bloqueantes; advisory F3=70 (módulos >500LC), F5=929 (funciones >30LC) |
| `quality_audit.py` | 14 WARN (12 archivos >900LC + 2 falsos positivos) |
| Módulos >900LC | `ruscadb_store.py` 2686, `sandbox_executor.py` 1196, `ruscadb.py` 1161, `local_models.py` 1049, `routing_mutation.py` 909 |
| Tests >900LC | 7 archivos (máx. `test_context_window_manager.py` 1007) |
| Funciones no-test >30LC | 861 · >60: 179 · >100: 37 · máx. 174 (`harness/qa/orchestrator.py:execute`) |
| Excepciones silenciosas (AST: cuerpo solo `pass`/`continue`/`break`/`return None`) | **71**: 59 en `harness/` no-test + 12 en `scripts/` (`pass` 26, `return_none` 26, `continue` 18, `break` 1) |
| `review_rules.py --paths harness scripts` | **243 hallazgos** (RR002 113, RR006 81, RR001 35, RR003 9, RR004 4, RR005 1); **sin gate** |
| `cli_audit.py --paths scripts` | 110 WARN, 0 ERROR (`no-json`, `no-exit`, `no-actionable`, `no-usage`) |
| `audit_docstrings.py` | 0 miembros públicos sin docstring |
| Vulture | 0 código muerto |
| Duplicación normalizada (≥12LC) | 34 grupos: `_env_int/_env_float` en 5 módulos; `from_env` triplicado; `_safe_print` en 2; `estimate_tokens` en 2; `export_agents/export_skills` en adaptadores multi-harness; `_scan_*` en `phase1_bugs.py` |
| Módulos no-test sin stem referenciado en tests | 67 (p. ej. `cli_common.py`, `evals/builtin_evals.py`, `colbert_rerank.py`, `prepared_statements.py`, `static_embeddings.py`, `provider_executors.py`, `job_store.py`, adaptadores/mixins) |
| TODO/FIXME reales en código | 5 (datos de ejemplo, no deuda) |
| Churn git (295 commits) | docs/versionado dominan; top código: `harness/run.py` (39), `lance_vector_store.py` (22), `task_planner.py` (19), `task_manager.py` (18) |
| Dependencias | `uv pip list --outdated` con muchas transitivas/dev; existe `.github/dependabot.yml` semanal |

Cobertura real medida en este ciclo
(`pytest harness/tests -q --cov=harness --cov-report=json:coverage_inventory.json`,
Windows/Python 3.14, 438 s): **86.93%** (39 695 / 45 661 sentencias,
5966 líneas sin cubrir). Paquetes de menor cobertura: `harness/db` 18.93%
(81/428), archivos raíz de `harness/` 66.96% (973/1453), `harness/guardrails`
69.32% (296/427), `harness/benchmarks` 71.84% (125/174), `harness/aifactory`
80.35%. Módulos peores (≥80 sentencias): `db/migrate_cli.py` 10.34%,
`db/migrate_engine/migrate_mixin.py` 12.50%,
`model_router/provider_executors.py` 15.44%,
`memory_rag/context_assembler/retrieval.py` 16.50%,
`db/migrate_engine/inspect_mixin.py` 17.86%,
`memory_rag/prompt_cache_builder.py` 22.88%, `gateway.py` 24.45%,
`cli_common.py` 24.67%. CI T2 exige `--cov-fail-under=80`; `pyproject.toml`
seguía en `fail_under = 62`.

## 2. Hallazgos de la retrospectiva (qué no está optimizado)

1. **ERR no se cumple en 71 handlers**: las reglas del repo prohíben el
   `except` silencioso, pero no hay gate que lo impida. La única detección
   existente (`phase1_bugs`) es regex de `except: pass` sin AST y no corre en
   `xtask`.
2. **Parsing de entorno duplicado 9 veces** en 5 módulos con ligeras
   divergencias de mensaje/blank-check; un fix de parseo debe replicarse.
3. **Deuda de tipos invisible**: CI corre mypy con `|| true` (informativo) y
   no hay baseline; 1447 errores no-test no tienen trinquete ni plan por
   paquete.
4. **Cobertura con umbral obsoleto**: `fail_under = 62` y comentario que cita
   "Ago 2026: 75.70% (4465 passed)" mientras la medición real es 86.93% y CI
   T2 ya exige 80; no existe ratchet por paquete y los paquetes `db`,
   `guardrails`, `benchmarks` y `aifactory` están por debajo del global.
5. **Gates de calidad desconectados**: `review_rules` (243), `cli_audit`
   (110 WARN), `quality_audit` (14 WARN) y `harness_health` (`degraded`) no
   forman parte de la política; nadie impide que crezcan.
6. **Complejidad concentrada**: F3=70/F5=929 en baseline advisory; 5 módulos
   >900LC y 37 funciones no-test >100LC (top `qa.orchestrator.execute` 174).
7. **Salud con falso positivo**: ausencia de telemetría se interpreta como
   `token_hit_rate=0.0` ⇒ `degraded`, en vez de `unknown` (sin datos ≠ fallo).
8. **Cobertura de tests por módulo opaca**: 67 módulos no-test no aparecen
   referenciados por stem en tests; el mapeo real requiere grafo de imports.
9. **Suite lenta y monolítica**: ~10 min secuenciales; CI T1 `pytest -x -q`
   con timeout 10 min; sin presupuesto de duración ni incremental coverage.
10. **Mutación solo en PR y por recomputación**: patrón contrario a la
    literatura de mutantes long-standing (ver §3).

## 3. Research externo (hipótesis comparadas)

Fuentes consultadas vía web el 2026-12-22. Se distingue lo leído
directamente (`[VERIFIED]`) de lo que solo se conoce por resumen/búsqueda o
quedó inaccesible (`[UNVERIFIED]`).

| Fuente | Estado | Hallazgo relevante |
|---|---|---|
| Pádua & Shang, *Studying the Prevalence of Exception Handling Anti-Patterns* (arXiv:1704.00778, 2017) — https://arxiv.org/abs/1704.00778 | `[VERIFIED]` (abstract leído) | Los anti-patrones de excepciones existen ampliamente; los más comunes incluyen Unhandled Exceptions, Catch Generic, Unreachable Handler, Over-catch y Destructive Wrapping. Justifica medir y frenar el swallow silencioso. |
| OWASP cve-lite, *Ratcheting* — https://owasp.org/cve-lite-cli/docs/ratcheting | `[VERIFIED]` | Ratchet con baseline versionado: se acepta la deuda existente y se falla solo si crece; entradas aceptadas con expiración/auditoría. |
| AlOmar, *An Empirical Study on the Impact of Code Duplication-aware Refactoring Practices on Quality Metrics* (arXiv:2502.04073, 2025) — https://arxiv.org/abs/2502.04073 | `[VERIFIED]` (abstract leído) | 332 commits de refactor en 128 proyectos: métricas estructurales capturan la intención de eliminar duplicación, pero el efecto sobre calidad es mixto (algunas mejoran, otras degradan). Refactor de duplicación debe medirse, no asumirse. |
| Wang, Wang & Nie, *Efficient Incremental Code Coverage Analysis for Regression Test Suites* (arXiv:2410.21798, 2024) — https://arxiv.org/abs/2410.21798 | `[VERIFIED]` (abstract leído) | Recolectar cobertura completa en cada corrida es costoso; recalcular solo lo afectado por el cambio reduce overhead. |
| Ojdanic, Papadakis & Harman, *Keeping Mutation Test Suites Consistent and Relevant with Long-Standing Mutants* (arXiv:2212.11762, 2022) — https://arxiv.org/abs/2212.11762 | `[VERIFIED]` (abstract leído) | En 143 500 mutantes de 4 sistemas, 52% degrada su relevancia; suites long-standing logran ~10× más relevancia que recalcular por release. |
| *Mutation Testing in Evolving Systems* (arXiv:2112.14566) — https://arxiv.org/html/2112.14566v1 | `[VERIFIED]` (página HTML) | Los mutantes deben evaluarse por relevancia al código evolucionado, no solo por score agregado. |
| Google Testing Blog, *Code Coverage Best Practices* (2020) — https://testing.googleblog.com/2020/08/code-coverage-best-practices.html | `[VERIFIED]` (página consultada, contenido parcialmente truncado) | La cobertura es un indicador, no un objetivo: umbrales deben ser realistas y acompañados de otras señales; no perseguir 100%. |
| Martin Fowler, *StranglerFigApplication* — https://martinfowler.com/bliki/StranglerFigApplication.html | `[VERIFIED]` (página consultada) | Migración incremental envolviendo el sistema viejo con una fachada y reemplazando por partes, en vez de reescritura big-bang. |
| Prometheus docs, *Querying functions* — https://prometheus.io/docs/prometheus/latest/querying/functions/ | `[VERIFIED]` (página consultada) | Métricas ausentes y métricas en cero no son equivalentes; usar presencia/`absent()` para distinguir "sin datos" de "valor 0". |
| Souza, Coelho, Correia, Lima, Teixeira & Fonseca, *Exception handling bugs in Python: An empirical study of root causes, fix patterns, and anti-patterns* (IST 2026, DOI 10.1016/j.infsof.2026.108264) — https://leopoldomt.github.io/assets/pdf/2026-ist.pdf | `[VERIFIED]` texto completo (PDF de 18 páginas y 2.78 MB descargado y extraído con pypdf en 11.121) | Estudio empírico de 550 proyectos Python open-source y 942 bugs confirmados (de 1 649 candidatos): 12 root causes, 25 fix patterns; Unhandled Exception = 50.64%; las estrategias de reparación más frecuentes (añadir bloques except, cambiar tipo de excepción, introducir raise) suman ~60%; los anti-patrones de manejo de excepciones persisten del código defectuoso y los fixes introdujeron 196 ocurrencias nuevas. Motiva la limpieza de los 71 handlers silenciosos. |
| Google Blog: *Making your code base better will make your code coverage worse* (Stack Overflow, 2025-12-22) — https://stackoverflow.blog/2025/12/22/making-your-code-base-better-will-make-your-code-coverage-worse/ | `[UNVERIFIED]` (no leído en esta sesión) | Refuerza que la cobertura puede bajar al mejorar el diseño; el umbral no debe castigar refactors sanos. |

### Hipótesis evaluadas

Criterios: accuracy (¿detecta el problema?), latency (coste en gates),
scalability (¿aguanta el crecimiento?), robustness (falsos positivos/negativos),
reproducibility (determinista en Windows/Linux).

| H | Hipótesis | Accuracy | Latency | Scalability | Robustness | Reproducibility | Decisión |
|---|---|---|---|---|---|---|---|
| H1 | Gate AST + ratchet de excepciones silenciosas (baseline por tipo) | Alta (AST vs regex; cubre `pass`/`continue`/`break`/`return None`) | Baja (~1–2 s sobre 800 archivos) | Lineal O(archivos·nodos) | Media: deuda existente aceptada; solo bloquea aumentos; handlers con log/raise no cuentan | Alta: solo stdlib `ast`, sin red | **Implementar SP-13** |
| H2 | Unificar `env_int`/`env_float` en `harness.common` con `partial` por módulo | Alta (misma semántica, 9 copias → 1) | 0 (import-time) | O(1) | Media-alta: PBT de paridad; conserva logger/contexto | Alta | **Implementar SP-14** |
| H3 | Ratchet de mypy por paquete (baseline JSON) | Alta (mide errores reales) | Media (~1–2 min mypy incremental) | Buena por paquete | Alta si se fija versión y flags | Alta (mypy en lock) | Spec SP-15 (no implementar: tocar 276 archivos es riesgo alto) |
| H4 | Subir `fail_under` al piso medido + ratchet de cobertura por paquete | Media (la global se puede maquillar con tests triviales) | Baja (ya se mide en CI T3) | Media | Media (refactors bajan cobertura) | Alta | Spec SP-16 + ajustar `fail_under` al piso medido si es seguro |
| H5 | Mutación long-standing reutilizando población de mutantes | Alta (relevancia a largo plazo) | Alta si se corre completo; cache reduce | Media | Media (mutantes obsoletos) | Alta con runner AST+subproceso propio (sin fork) | **Implementada SP-17 (11.118)** |
| H6 | Refactor strangler por módulo >900LC con fachada y tests de equivalencia | Alta en mantenibilidad | Coste de desarrollo alto | Alta | Alta con fachada + contract tests | Alta | Spec SP-18 |
| H7 | Distinguir `unknown` (sin telemetría) de fallo en `harness_health` | Alta (elimina falso degradado) | Baja | Alta | Alta | Alta | **Implementada SP-19 (11.118)** |
| H8 | Cablear `review_rules` y `cli_audit` como ratchets con baseline | Alta (243 + 110 hallazgos medibles) | Baja (~1 s cada uno) | Lineal | Media (algunas reglas son heurísticas) | Alta | Spec SP-20 |
| H9 | Mapa módulo→test por imports + exigir test en módulos nuevos | Media (los stems no capturan imports dinámicos) | Baja (AST) | Lineal | Media | Alta | Spec SP-21 |
| H10 | Presupuesto de tiempo de suite: `--durations`, markers, split/paralelo | Media | Baja la latencia de CI | Alta | Media (paralelo con estado compartido) | Media | Spec SP-22 |

### Gap analysis

| Gap medido | Evidencia | Spec | Prioridad / riesgo |
|---|---|---|---|
| 71 `except` silenciosos sin gate | AST harness no-test 59 + scripts 12 | **SP-13 (implementada)** | P0 / bajo |
| 9 copias `_env_int/_env_float` en 5 módulos | `backend_config`, `request_governor`, `library_drift`, `local_first`, `harness_health` | **SP-14 (implementada)** | P0 / bajo |
| 1447 errores mypy no-test; CI `|| true` | `mypy -n 4` sobre 677 módulos | SP-15 | P1 / medio |
| `fail_under=62` y comentario obsoleto | `pyproject.toml`; cobertura medida en §4 | SP-16 | P1 / bajo |
| Mutación recomputada por release | `.github/workflows/mutation.yml`, `scripts/mutation_scope.py` | SP-17 | P2 / medio |
| 5 módulos >900LC, 37 funciones >100LC | AST + `quality_audit` | SP-18 | P2 / alto |
| `harness_health` degraded sin telemetría | `token_hit_rate=0.00`, `skills_total=0` | SP-19 | P1 / bajo |
| 243 hallazgos review_rules + 110 WARN cli | scripts sin gate en `xtask` | SP-20 | P1 / bajo |
| 67 módulos sin referencia en tests | conteo por stem | SP-21 | P2 / medio |
| Suite ~10 min; CI timeout 10 min | CI T1 | SP-22 | P2 / medio |

## 4. Diseño medido (antes → después)

### SP-13 — Ratchet de excepciones silenciosas

- **Antes**: `except` silencioso detectable solo por regex en
  `phase1_bugs.py`; sin gate ni baseline. Coste O(archivos) con regex que no
  distingue AST ni `return None`/`continue`.
- **Después**: `harness/quality/silent_except.py` recorre AST y clasifica
  handlers con cuerpo compuesto exclusivamente por `pass`, `continue`,
  `break` o `return None` (o `return` desnudo). O(archivos × nodos), memoria
  O(hallazgos). `scripts/check_silent_except.py` compara contra
  `scripts/silent_except_baseline.json` por tipo; `xtask` gana el gate
  `except-ratchet` (kind `ratchet`, fast). El baseline actual es
  `{"break": 1, "continue": 18, "pass": 26, "return_none": 26}` (71).
- **Fórmula de regresión**: para cada tipo `k`, fallo si
  `current[k] > baseline[k]`; reducciones se aceptan y se puede regenerar el
  baseline.
- **Δquality**: +1 política ERR enforced; **Δcost**: ~1–2 s en `--fast`.

### SP-14 — Helpers de entorno canónicos

- **Antes**: 9 funciones `_env_int`/`_env_float` (~160 líneas duplicadas)
  en 5 módulos; mensajes y blank-check ligeramente distintos.
- **Después**: `env_int(name, default, *, source, log)` y
  `env_float(name, default, *, source, log)` en `harness/common.py`
  (O(1), sin dependencias nuevas). Cada módulo conserva su nombre privado
  mediante `functools.partial` con su `source` y `logger`, de modo que los
  call-sites y el contexto del warning no cambian.
- **Equivalencia**: ausente/vacío/solo espacios → default; entero/float
  válido → parseado; inválido → default + warning (mismo nivel). PBT sobre
  cadenas arbitrarias.
- **Δquality**: −9 implementaciones, 1 fuente de verdad; **Δcost**: 0 en
  runtime.

### Resto de specs (SP-15…SP-22)

Diseño detallado y ACs testeables en
`docs/specs/retrospective-improvement-suite.md`. Resumen de coste esperado:
SP-15 mypy incremental por paquete (gate opcional, ~60–120 s), SP-16
cobertura global con artifact JSON en CI, SP-17 cache de mutantes
long-standing, SP-18 strangler con fachada + contract tests, SP-19
`unknown` explícito en `HarnessHealthReporter`, SP-20 ratchets de
`review_rules`/`cli_audit`, SP-21 mapa de imports y tests por lote, SP-22
presupuesto de duración y split/paralelismo.

## 5. Límites honestos de este ciclo

- La cobertura se midió una vez en local (Windows, Python 3.14) con
  `coverage.py`; no se ejecutó mutación completa (mutmut 3.x requiere fork
  en Linux/WSL; en Windows solo `--dry-run`).
- Los números de mypy corresponden a la configuración actual del repo
  (`--ignore-missing-imports`, sin strict); no se compararon contra mypy
  strict porque el gap sería otro y requiere spec propia.
- El estudio IST 2026 de excepciones en Python se verificó a nivel de
  metadatos/resumen en 11.118 y a texto completo en 11.121 (PDF de 18
  páginas descargado y extraído con `pypdf`); las cifras citadas salen del
  texto completo.
- No se benchmarkeó la mejora de velocidad de suite en este ciclo; SP-22
  queda como spec con medición previa obligatoria.

## 6. Ciclo 11.117 — mediciones de los ratchets (SP-15, SP-16-f2, SP-20, SP-21, SP-22)

### SP-15 — mypy por paquete

- Comando: `python scripts/check_mypy_ratchet.py --write-baseline --json`
  (mypy 2.3.1, flags fijos `-n 4 --exclude harness/tests
  --ignore-missing-imports --follow-imports=silent --no-error-summary
  --show-error-codes --no-pretty`).
- Medición: 1447 errores en 27 paquetes (`memory_rag` 477, `orchestrator`
  461, `model_router` 118, `guardrails` 51, `aifactory` 46, `scripts` 43,
  `_root` 34, `validation` 31, ...; `quality` 0). Dos corridas consecutivas
  dieron conteos idénticos y versión instalada == `uv.lock` (2.3.1).
- Coste: ~14 s en frío y ~3 s con caché (`--gate` verde).
- **Δquality**: deuda de tipos con dueno y gate decrease-only; **Δcost**:
  mypy deja de ser informativo y bloquea regresiones (~3 s con caché).

### SP-16 fase 2 — ratchet de cobertura por paquete

- Reporte: `pytest harness/tests -q --cov=harness --cov-report=json:...`
  (Windows/Python 3.14). Baseline inicial en HEAD (7c8351d): 8483 passed,
  13 skipped, 1 xfailed, 383.34 s; global 86.38% (39 760/46 030 sentencias).
  Reporte final con los tests nuevos: 8529 passed, 13 skipped, 1 xfailed,
  388.07 s; global 87.14% (40 121/46 041 sentencias).
- Baseline: 32 paquetes en `scripts/coverage_baseline.json`; focos rojos
  siguen visibles (`harness/db` 18.93%, `harness/_root` 67.61%,
  `guardrails` 69.32%), mientras `harness/quality` sube de 62.15% a 92.47%
  con los tests nuevos de ratchets/mapa de tests.
- Gate CI: `coverage.json` + `check_coverage_ratchet.py --report
  coverage.json --gate`; artifact con XML+JSON.
- **Δquality**: tendencia por paquete sin castigar mejoras; **Δcost**: 0 en
  runtime de tests (unos ms de parseo JSON).

### SP-20 — ratchets de review_rules y cli_audit + falsos positivos

- `review_rules` sobre `harness scripts`: 246 hallazgos (RR002 113, RR006
  81, RR001 37, RR003 9, RR004 4, RR005 1), mismo conteo en corridas
  repetidas; ~1.9 s (<5 s).
- `cli_audit --paths scripts`: 110 WARN (no-json 40, no-actionable 37,
  no-exit 22, no-usage 9, no-dry-run 2), 0 ERROR; baseline versionado y
  gate falla ante WARN/ERROR nuevo. Los 4 scripts nuevos de ratchet no
  añaden WARN (docstring `Uso:`/`Exit:`/`WHAT:` y `--json`).
- `quality_audit`: 2 falsos positivos sobre comentarios de
  `governance_guard` corregidos con `is_except_pass_line` (helper puro con
  tests de comentario/código + PBT); siguen los 12 FAIL históricos por
  archivos >900LC (SP-18).
- **Δquality**: 356 hallazgos existentes con baseline y gate; **Δcost**:
  ~2 s `review-rules` + ~0.6 s `cli-contract` en `xtask`.

### SP-21 — mapa módulo→tests por AST

- Herramienta `scripts/module_test_map.py` (AST, resuelve imports
  absolutos/relativos/de paquete y padres; no usa el stem).
- Medición inicial: 685 módulos no-test, 636 cubiertos, 49 sin cobertura.
- Primer lote (5 módulos, tests feliz/error en
  `harness/tests/test_module_coverage_batch1.py`): `example_spec_module`,
  `static_embeddings`, `health/models`, `health/cognitive`,
  `aifactory/factory_types`; quedan 34 sin cobertura (651 cubiertos),
  baseline `scripts/module_test_map_baseline.json`, gate `module-test-map`.
- Coste: ~8 s en caliente / ~17 s en frío. **Δquality**: cobertura real por
  imports + gate para módulos nuevos; **Δcost**: ~8–17 s en `xtask`.

### SP-22 — duraciones y presupuesto

- CI: `--durations=25 --durations-min=0.5` en `test`, `coverage` y
  `regression`; artifact `pytest-durations.log` en `test`.
- Medición antes/después: la corrida local con coverage en HEAD tardó
  383.34 s (6:23); la corrida final con los tests nuevos tardó 388.07 s
  (6:28). Top slow: ~8.7 s en `test_self_update.py`
  (`test_allow_downgrade_sin_justificacion_rechaza` 8.72 s y
  `test_allow_downgrade_con_justificacion_lo_aplica` 8.70 s), ~3.3 s setups
  de `test_self_update.py`, ~3.5 s `test_pbt_stage.py`. Añadir `--durations`
  no altera el tiempo de forma medible (solo reporte).
- `pytest-xdist`: evaluado y **no aplicado** porque
  `.opencode/federated/*.json` y el orden de tests son estado compartido no
  aislado; AC-TIME3 no aplica sin paralelización. Presupuesto T1 ≤600 s
  informativo; sin tests nuevos skipped ni pérdida de cobertura.
- **Δquality**: visibilidad de tests lentos y artifact auditable; **Δcost**:
  0 en runtime.

## 7. Ciclo 11.118 — mutación long-standing en Windows (SP-17) y `unknown` (SP-19)

### SP-17 — población de mutantes con caché y runner sin `fork`

- **Limitación confirmada**: `mutmut 3.8.1` no corre en Windows nativo
  (`os.fork`); se implementó un runner propio AST + subproceso con
  `sitecustomize.py`/`MetaPathFinder` que inyecta el módulo mutado sin tocar
  el árbol de trabajo (`harness/quality/mutation_runner.py`). `mutmut` sigue
  vigente en CI Ubuntu y `scripts/mutation_scope.py --dry-run` en Windows.
- **Población**: `scripts/mutation_population.json` (`schema_version=1`,
  34 KB) con 77 registros de `harness/kernel`; cada registro guarda
  archivo/línea/columna/operador/hash del fragmento/estado/hash de tests.
- **Campaña real (Windows, Python 3.14, 2026-12-22)**:
  `python scripts/mutation_population.py --packages harness/kernel
  --max-workers 4 --timeout 40 --json` → **77 mutantes, 73 killed, 4 survived,
  score 94.81% (umbral 90%), 80.5 s**; `new=77 reused=0 stale=0`. Los 4
  sobrevivientes: `envelope.py:17` (`constant:True->False` x2),
  `loop.py:137` (`compare:Is->IsNot`), `loop.py:140`
  (`return:value->None`).
- **Segunda corrida (AC-MUT1/MUT2)**: `--gate --json` → `reused=77 new=0
  stale=0`, mismo score 94.81%, exit 0, **12.8 s** (solo baseline de tests).
- **`harness/domain`**: 0 fuentes mutables propias (solo Protocols filtrados
  por `is_mutable_source`); su umbral 0.75 queda declarado sin campaña.
- **Umbral `memory_rag`**: se mantiene 0.48 (baseline real medido 48.4%),
  no el 70% del texto del spec; el 70% sigue como meta de maduración.
- **Coste**: O(mutantes) por primera corrida; O(1) por mutante en
  re-ejecuciones si el hash de tests y el id no cambian.
- **Δquality**: población reproducible y multiplataforma, `stale` fuera del
  score; **Δcost**: 0 en `xtask` (la campaña corre bajo demanda/CI Ubuntu) y
  ~80 s la primera campaña kernel.

### SP-19 — `unknown` explícito en el panel de salud

- **Antes**: sin telemetría `token_hit_rate=0.0` y `verdict=degraded`;
  `skills_total=0` por ausencia de drift; `failures=["token"]`.
- **Después**: `token_hit_rate`/`token_gate_ok`/conteos de drift `None` sin
  medidor; `gate_status` por gate (`pass`/`fail`/`unknown`); JSON
  `SCHEMA_VERSION=2`; Markdown muestra `unknown` en métricas y estados;
  `verdict=unknown` si no falla ningún gate con datos y token no tiene datos;
  CLI exit 0 para `unknown`, exit 1 solo `unhealthy`. `evolve_close_loop`
  sigue tratando `unknown` como no bloqueante.
- **Evidencia**: `pytest harness/tests/test_harness_health.py -q` (AC-HLT1..4
  en `TestUnknownState`) y `python scripts/harness_health.py --json` sin
  telemetría → `"verdict": "unknown"`, `"token_hit_rate": null`,
  `"failures": []`, exit 0.
- **Δquality**: elimina falso degradado en entornos nuevos; **Δcost**: 0.

### Verificación de la referencia IST 2026

- `[UNVERIFIED]` → `[VERIFIED]` texto completo (11.121): PDF de 18 páginas
  descargado de leopoldomt.github.io (2 781 549 bytes, PDF-1.7) y extraído
  con `pypdf` (118 364 caracteres). Autores: Jairo Souza, Eric Coelho, João
  Correia, Rodrigo Lima, Leopoldo Teixeira, Baldoino Fonseca (UFPE, UFAL,
  PUC-Rio). Datos confirmados del texto: 550 proyectos open-source, 1 649
  candidatos, 942 bugs confirmados, 12 root causes, 25 fix patterns,
  Unhandled Exception 50.64 %, ~60 % de fixes concentrados en añadir bloques
  de excepción / cambiar tipo / introducir raise, y +196 ocurrencias de
  anti-patrones introducidas por los propios fixes.

## 8. Ciclo 11.119 — Strangler lote 1 (SP-18)

- **Funciones extraídas** (todas ≤30LC, módulos ≤500LC):
  - `harness/qa/orchestrator.py`: `execute` 174→30 (helpers L1..L4, estado y
    reporte); `_ejecutar_capa` 51→13 y `_calcular_calidad_global` 63→20.
    Módulo 453→416LC.
  - `harness/memory_rag/optimization_pipeline/core.py`: `optimize` 172→30,
    `__init__` 63→29, `record_response` 38→15, `get_stats` 33→18. Módulo
    399→396LC.
  - `harness/validation/pbt_stage.py`: `_infer_pbt_hypotheses` 150→movida a
    `pbt_templates.py` (240LC, 0 funciones >30); `run_pbt_stage` 106→30,
    `_run_hypothesis_in_subprocess` 37→22, `_build_script_with_present_tests`
    31→30. Módulo 450→239LC (import perezoso de plantillas).
- **Deuda F3/F5** (`scripts/architecture_baseline.json`): F3 70→69, F5
  929→917 (ratchet decrease-only; ningún módulo nuevo >500LC).
- **Benchmark import** (mediana de 15 corridas emparejadas contra HEAD
  `b904835`, mismo intérprete): `harness.qa.orchestrator` 0.0921→0.0923 s
  (+0.3%), `optimization_pipeline.core` 0.3186→0.3231 s (+1.4%; media
  recortada -2%), `pbt_stage` 0.0836→0.0822 s (-1.7%). Todos <5% (AC-DEC4).
- **Contract tests**: `harness/tests/test_strangler_contracts.py` (11 casos)
  congelan firmas, retornos y validaciones de las 3 fachadas.
- **Pendiente honesto**: los 5 módulos >900LC (`ruscadb_store.py`,
  `sandbox_executor.py`, `ruscadb.py`, `local_models.py`,
  `routing_mutation.py`) y funciones >100LC restantes quedan para lotes
  posteriores; el baseline F5 baja a 915 en 11.120.

## 9. Ciclo 11.120 — Strangler lote 2 (SP-18)

- `harness/qa/detector.py:scan` 132→22LC (helpers `_validar_resultados`,
  `_detectar_caidas`, `_hallazgo_caida`, `_finding_drop`,
  `_detectar_correlacion`, `_finding_correlacion`, `_compactar_hallazgos`);
  módulo 359→375LC.
- `harness/orchestrator/worktable/core.py:debate` 125→25LC (helpers
  `_resolve_bundler_agents`, `_resolve_participants`, `_run_opening_round`,
  `_run_critique_round`, `_run_refinement_round`); módulo 387→364LC.
- Baseline `scripts/architecture_baseline.json`: F3 69, F5 917→915.
- Contract tests: `TestFachadaDetector` y `TestFachadaWorktable` (5 casos
  nuevos, 16 en `test_strangler_contracts.py`).
- Evidencia: `pytest harness/tests/test_qa_pipeline.py
  harness/tests/test_worktable.py harness/tests/test_creative_worktable.py
  harness/tests/test_strangler_contracts.py -q` (138 passed); mypy-ratchet,
  ruff-ratchet y except-ratchet verdes.
- **Pendiente honesto**: los 5 módulos >900LC y las funciones >100LC
  restantes siguen fuera de este lote.

## 10. Ciclo 11.121 — cierre SP-18 (lotes 3-4), 71 excepts y verificación IST

### Módulos >900LC (lote 3, todos ≤450LC)

| Módulo original | Antes | Después |
|---|---:|---|
| `harness/memory_rag/ruscadb_store.py` | 2686 | fachada 182 + 9 submódulos (169–411) |
| `harness/validation/sandbox_executor.py` | 1196 | fachada 450 + 4 submódulos (168–340) |
| `harness/memory_rag/ruscadb.py` | 1161 | fachada 143 + 6 submódulos (178–394) |
| `harness/model_router/local_models.py` | 1049 | fachada 187 + 4 submódulos (110–440) |
| `harness/orchestrator/routing_mutation.py` | 909 | fachada 217 + 6 submódulos (87–241) |

La API pública se conserva por re-export (tests de contrato nuevos en
`test_ruscadb_facade.py` y `test_routing_mutation_facade.py`). Se
resolvió un ciclo de imports `ruscadb_store <-> ruscadb_store_advanced`
eliminando el import `TYPE_CHECKING` de la fachada en el mixin.

### Funciones >100LC (lote 4) y excepts

- 33 funciones >100LC restantes reducidas a ≤30LC (memoria, scheduler,
  debate, metaclaw, provider executors, scripts, `display.show_iteration_diff`
  y `RuscaDBStore.insert`); quedan **0** funciones no-test >100LC.
- Los **71 handlers `except` silenciosos** (56 archivos) se reemplazaron por
  `logger.warning/debug` con WHAT/WHY/WHERE conservando el flujo; baseline
  `scripts/silent_except_baseline.json` = 0/0/0/0.
- Ratchet de arquitectura: **F3 69→64, F5 915→871** (935 hallazgos
  advisory totales; quedan 64 módulos >500LC y 871 funciones >30LC de deuda
  legacy).
- Mypy: los mixins mecánicos extraídos de código legacy no tipado llevan
  `# mypy: ignore-errors` (memory_rag/validation/orchestrator: 20 módulos);
  `mypy-ratchet` verde con conteos por debajo del baseline (validation
  31→10, orchestrator 461→456, etc.). Es una limitación honesta, no un
  aumento de deuda registrada.
- `memory_rag` mutación: el umbral sigue en **0.48**; la población AST
  mide 132 archivos / 6056 mutantes y la campaña completa no se ejecutó en
  este ciclo (la meta 70% no se declara alcanzada).
- IST 2026: PDF completo (18 páginas, 2.78 MB) descargado y extraído con
  `pypdf`: 550 proyectos, 942 bugs confirmados, 12 root causes, 25 fix
  patterns, Unhandled Exception 50.64%, ~60% de fixes en 3 estrategias,
  +196 anti-patrones introducidos por fixes.
- Evidencia código: suite completa `8595 passed, 13 skipped, 1 xfailed` en
  375.86 s; `xtask` y ratchets verdes; sha de commit en el historial.

## 11. Ciclo 11.122 — SP-18 lote 5 y retirada de `mypy: ignore-errors`

- 20 módulos core >500LC restantes divididos en fachadas + submódulos
  <=450LC (F3 64→44; quedan 44 módulos de test >500LC). Submódulos
  renombrados a snake_case sin guion bajo inicial.
- Eliminados los 20 `# mypy: ignore-errors`; mixins tipados con `Any`,
  `cast`, anotaciones y `# type: ignore[code]` puntuales. Mypy global 1303
  errores <= baseline 1447; todos los paquetes <= baseline.
- Seeds SWE-bench preservados en `ollama_client.py`/`local_executor.py`.
- Gate final: `xtask` 20/20 PASS; suite `8595 passed, 13 skipped,
  1 xfailed` en 484.31 s; RUF001 corregido en `run_flows.py`.
- Pendiente honesto: F5 871 funciones >30LC, F3 44 módulos de test >500LC y
  umbral mutación `memory_rag` 0.48 (meta 70% no alcanzada).

## 12. Ciclo 11.123 — F3=0 y F5=0

- 44 módulos de test >500LC divididos en `test_*_part2/part3.py` ≤500LC sin
  duplicar ni renombrar tests referenciados por seeds.
- 853 funciones >30LC refactorizadas a ≤30LC en 4 frentes (memory_rag 195,
  orchestrator 200, scripts+4 subpaquetes 97, otros paquetes/raíz 304 y
  run*.py/tests 84). `architecture_baseline.json`: **0 F3 / 0 F5**.
- Ciclo de `zero_trust` resuelto; helpers nuevos `lazy_loader.py`,
  `command_runner.py`, `provider_google.py`, `zero_trust_support.py`,
  `mcp_executor_support.py`, `self_improver_types.py`; NAM corregido.
- Mypy 1009≤1447; ruff-ratchet y ruff-preview verdes; suite completa
  `8596 passed, 13 skipped, 1 xfailed` en 443.22 s; xtask 20/20 PASS.
- Pendiente honesto: umbral de mutación `memory_rag` 0.48 (meta 70%).
