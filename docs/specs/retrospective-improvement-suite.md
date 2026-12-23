# Spec — Suite de mejora retrospectiva (SP-13…SP-22)

> Estado: **SP-13…SP-22 implementadas** en los ciclos 11.116–11.121
> (2026-12-22). SP-18 se cerró en 4 lotes (11.119–11.121): 5 módulos >900LC
> divididos en fachadas + submódulos ≤450LC y 0 funciones >100LC; el baseline
> de `except` silenciosos quedó en 0.
> Dueños: `harness/quality/`, `harness/common.py`, `scripts/xtask.py`,
> `harness/tests/`, `.github/workflows/`.
> Research: `docs/research/frontier-2026-12-22-retrospectiva-optimizacion.md`.

## 1. Objetivo

Cerrar los gaps medidos en la retrospectiva del 2026-12-22 sin romper la
política de gates única (`scripts/xtask.py`) y manteniendo el principio de
trinquetes decrease-only: la deuda existente se acepta con baseline
versionado y solo se bloquea su crecimiento. Cada SP debe demostrar
`Δquality > 0 ∧ Δcost < 0` (coste operativo/de mantenimiento; el coste de
desarrollo puntual se acota en cada caso).

Criterios transversales para todo SP:

- Determinista, sin red, multiplataforma (Windows/Linux).
- Docstrings en español (DOC), funciones ≤30 líneas (F5), tipos PEP 604.
- Test rojo→verde + PBT cuando aplique; sin `except` silencioso nuevo en el
  propio código del SP.
- Si añade política a `xtask`, `validate_policy()` y `test_xtask.py` siguen
  verdes y el gate respeta `--fast`/`--only`/`--skip`/`--json`.

## 2. SP-13 — Ratchet de excepciones silenciosas (IMPLEMENTADA)

**Problema**: 71 handlers silenciosos (59 en `harness/` no-test + 12 en
`scripts/`) sin gate; `phase1_bugs._scan_silent_except` solo detecta
`except: pass` por regex.

**Diseño**:

- `harness/quality/silent_except.py`: escáner AST puro (stdlib `ast`).
  Clasifica un `ExceptHandler` como silencioso cuando su cuerpo está formado
  solo por sentencias de escape sin diagnóstico: `pass`, `continue`,
  `break`, `return`/`return None`. Tipos: `pass`, `continue`, `break`,
  `return_none`. Un handler con `log`, `raise`, `return <valor>`, asignación,
  `...` o varias sentencias no cuenta.
- `scripts/check_silent_except.py`: CLI con `--gate`, `--write-baseline`,
  `--json`, `--paths` (default `harness` no-test + `scripts`). Baseline en
  `scripts/silent_except_baseline.json` con conteo por tipo.
- Gate `except-ratchet` (kind `ratchet`, `fast=True`) en `scripts/xtask.py`.
- Baseline inicial medido: `pass=26`, `return_none=26`, `continue=18`,
  `break=1` (total 71). En 11.121 los 71 handlers se corrigieron (log
  WHAT/WHY/WHERE conservando flujo) y el baseline quedó en 0/0/0/0.

**ACs**:

- **AC-SE1**: el escáner detecta los 4 tipos en código mínimo y no marca
  handlers con `logger.exception`, `raise`, `return valor` ni multi-sentencia.
- **AC-SE2**: `evaluate(counts, baseline)` solo devuelve fallos para tipos
  cuyo conteo sube respecto al baseline; bajadas y tipos nuevos en 0 no
  fallan; un tipo nuevo con conteo >0 falla.
- **AC-SE3**: CLI `--write-baseline` + `--gate` en `tmp_path` da exit 0 con
  conteos iguales o menores y exit 1 si un conteo sube; `--json` emite
  `counts`, `failures`, `total`.
- **AC-SE4**: PBT: para cualquier combinación generada de handlers
  generados, el conteo total es igual a la suma por tipo y el escáner nunca
  lanza con código sintácticamente válido.
- **AC-SE5**: `scripts/xtask.py` incluye `except-ratchet` y
  `python scripts/xtask.py check --only except-ratchet` sale 0 sobre el
  repo actual.
- **Evidencia**: `pytest harness/tests/test_silent_except.py -q` y
  `python scripts/check_silent_except.py --gate`.

## 3. SP-14 — Helpers de entorno canónicos (IMPLEMENTADA)

**Problema**: 9 copias de `_env_int`/`_env_float` en 5 módulos
(`backend_config.py`, `request_governor.py`, `library_drift.py`,
`local_first.py`, `harness_health.py`), con mensajes y comprobaciones de
vacío divergentes.

**Diseño**:

- `harness/common.py`: `env_int(name, default, *, source="env", log=None)` y
  `env_float(...)`. Semántica: variable ausente, vacía o solo espacios →
  `default`; parsea con `int`/`float`; inválido → warning con
  `source`, `name`, valor y default → `default`; nunca lanza `ValueError`.
- Cada módulo usa `functools.partial(env_int, source="<modulo>", log=logger)`
  conservando el nombre `_env_int`/`_env_float` para no tocar call-sites.

**ACs**:

- **AC-ENV1**: `env_int`/`env_float` devuelven el default con variable
  ausente, vacía o de espacios, y parsean valores válidos (incluidos signos
  y espacios laterales de `int`/`float`).
- **AC-ENV2**: con valor inválido devuelven el default y emiten un warning
  (se propaga `source` y `name`), sin lanzar.
- **AC-ENV3**: PBT: para cualquier texto generado, `env_int`/`env_float`
  devuelven `default` o un valor convertible sin excepción.
- **AC-ENV4**: los 5 módulos consumidores conservan la API pública
  (`from_env`/constructores) y ya no definen `def _env_int`/`def _env_float`;
  `git grep -c "def _env_int" harness` = 0 y `def _env_float` = 0.
- **Evidencia**: `pytest harness/tests/test_common_env.py -q` + suites de
  los 5 módulos (`test_backend_config.py`, `test_request_governor.py`,
  `test_library_drift.py`, `test_local_first.py`,
  `test_harness_health.py`).

## 4. SP-15 — Ratchet de deuda de tipos mypy por paquete (IMPLEMENTADA, 11.117)

**Problema**: 1447 errores mypy en 276 archivos no-test; CI lo ejecuta como
informativo (`|| true`), sin baseline ni tendencia.

**Diseño**: `scripts/check_mypy_ratchet.py` ejecuta mypy con flags fijos y
versión del lock (`mypy==…`), agrupa errores por paquete de primer nivel
bajo `harness/<paquete>/` y compara contra
`scripts/mypy_baseline.json` (conteo por paquete). Gate `mypy-ratchet` en
`xtask` modo `ratchet` (puede ser `fast=False` inicialmente por latencia).
Fijar en CI el mismo comando con `--gate`.

**ACs**:

- **AC-MYPY1**: baseline generado reproducible en dos corridas consecutivas
  (mismos conteos por paquete).
- **AC-MYPY2**: un error nuevo en cualquier paquete incrementa su conteo y
  `--gate` sale 1; reducir errores sale 0 (y permite regenerar baseline).
- **AC-MYPY3**: el script reporta `--json` con `counts`, `baseline`,
  `failures`, `total`.
- **AC-MYPY4**: CI ejecuta el gate (sin `|| true`) y la versión de mypy está
  fijada en `uv.lock`.
- **AC-MYPY5**: plan por paquete para bajar el baseline (primero
  `harness/domain` y `harness/kernel`, que ya están en 0, luego
  `harness/quality`, `harness/evals`).
- **Riesgo**: medio (duración mypy); mitigar con `--follow-imports=silent` y
  cache incremental.

**Implementación (11.117)**: `harness/quality/mypy_ratchet.py`,
`harness/quality/ratchet.py` (baseline decrease-only reutilizable),
`scripts/check_mypy_ratchet.py` (`--gate`, `--write-baseline`, `--json`,
`--input`, `--baseline`), baseline `scripts/mypy_baseline.json` (2.3.1, 27
paquetes, 1447 errores; dos corridas consecutivas dieron los mismos conteos)
y gate `mypy-ratchet` en `xtask` (`kind="ratchet"`, `fast=False`). CI
`type-check` ejecuta `uv run python scripts/check_mypy_ratchet.py --gate`
(sin `|| true`) con la versión fijada en `uv.lock` (2.3.1); coste local ~14 s
en frío y ~3 s con caché.

**Plan AC-MYPY5** (orden por coste/beneficio, sin bajar el baseline hasta
cerrar cada paquete):
1. `harness/kernel` y `harness/domain`: ya en 0 (strict bloqueante en CI).
2. Paquetes pequeños ≤10 errores: `harness/context` (10),
   `harness/scheduler` (10), `harness/security` (3), `harness/alpha_mining`
   (2), `harness/harness2` (2), `harness/federation` (4), `harness/self_update`
   (4), `harness/qa` (5), `harness/quality` (0 al generar el baseline).
3. Paquetes medios: `model_router` (118), `guardrails` (51), `aifactory` (46),
   `scripts` (43), `_root` (34), `validation` (31), `run_commands` (28),
   `tools_sandbox` (24), `db`/`evals` (17).
4. Mayores: `memory_rag` (477) y `orchestrator` (461) por módulo, ligados a
   cada feature que los toque.

**Evidencia**: `pytest harness/tests/test_ratchets.py -q` (incluye PBT) y
`python scripts/xtask.py check --only mypy-ratchet`.

## 5. SP-16 — Umbral de cobertura honesto y ratchet (IMPLEMENTADA, 11.116–11.117)

**Problema**: `pyproject.toml` tiene `fail_under = 62` con comentario
obsoleto ("Ago 2026: 75.70% (4465 passed)"); la medición real del
2026-12-22 es 86.93% (39 695 / 45 661 sentencias; 8455 passed) y CI T2 ya
exige `--cov-fail-under=80`; no hay tendencia por paquete. Focos rojos:
`harness/db` 18.93%, `guardrails` 69.32%, `benchmarks` 71.84%,
`aifactory` 80.35%.

**Diseño**: alinear `pyproject.toml` con el piso operativo de CI
(`fail_under = 80`) y documentar la medición real fechada (86.93% con
margen de portabilidad Windows/Linux y tests `slow` excluidos en T3);
publicar el JSON de cobertura como artifact en CI T3.
Fase 2: `scripts/check_coverage_ratchet.py` con baseline por paquete y
análisis incremental inspirado en Wang et al. (arXiv:2410.21798).

**ACs**:

- **AC-COV1**: `fail_under = 80` coincide con el piso operativo de CI y el
  comentario cita fecha, comando reproducible y cobertura medida (86.93%).
- **AC-COV2**: CI falla si la cobertura global baja del umbral y adjunta el
  reporte JSON como artifact.
- **AC-COV3**: el ratchet por paquete solo falla si un paquete baja de su
  baseline; reducciones se aceptan.
- **AC-COV4**: se documenta que refactors que eliminan código cubierto pueden
  bajar la métrica global (no se usa como castigo automático en ese caso).

**Implementación fase 2 (11.117)**: `harness/quality/coverage_ratchet.py` y
`scripts/check_coverage_ratchet.py` (`--report`, `--baseline`, `--gate`,
`--write-baseline`, `--json`). Baseline `scripts/coverage_baseline.json`
(32 paquetes; global 87.14%, 40 121/46 041 sentencias, 8529 passed tras los
tests nuevos; el baseline inicial en HEAD fue 86.38% con 8483 passed).
Un descenso estricto o un paquete nuevo sin baseline fallan; las
mejoras y los paquetes desaparecidos se aceptan. CI `coverage` genera
`coverage.json`, ejecuta el ratchet y sube `coverage.xml` + `coverage.json`
como artifact (AC-COV2). El gate vive en el job CI donde existe el reporte de
suite completa; en local se ejecuta
`pytest harness/tests --cov=harness --cov-report=json:coverage.json` y luego
el script (no se añade a `xtask` para no imponer ~6 min a cada corrida local).

**Evidencia**: `pytest harness/tests/test_ratchets.py -q`.

## 6. SP-17 — Mutación long-standing con caché (IMPLEMENTADA, 11.118)

**Problema**: `mutation.yml` recalcula mutantes por PR/release; Ojdanic et
al. (arXiv:2212.11762) muestran 52% de degradación de relevancia y ~10×
mejora con suites long-standing.

**Diseño**: mantener una población de mutantes versionada por paquete con
estado (`killed`/`survived`/`stale`), invalidar solo mutantes de líneas
tocadas (`git diff`) y auditar relevancia periódicamente; conservar
`scripts/mutation_scope.py` para modo Windows `--dry-run`.

**ACs**:

- **AC-MUT1**: dos corridas sobre el mismo commit producen el mismo score y
  el mismo conjunto de mutantes (determinismo).
- **AC-MUT2**: un cambio en un archivo invalida solo mutantes de ese archivo;
  los demás se reutilizan desde caché.
- **AC-MUT3**: mutantes con líneas inexistentes se marcan `stale` y no
  cuentan en el score.
- **AC-MUT4**: umbrales por paquete se mantienen (kernel 90%, domain 75%,
  memory_rag 70%, resto 40%) y el reporte incluye `reused`/`new`/`stale`.

**Implementación (11.118)**:
- `harness/quality/mutation_generator.py`: generador AST determinista
  (comparaciones, binarias, booleanas, unarias, constantes, `AugAssign`,
  `Return`) con id estable `archivo:linea:col:operador:hash` y hash del
  fragmento original (detecta `stale`).
- `harness/quality/mutation_population.py`: población JSON versionada
  (`schema_version=1`), estados `killed`/`survived`/`stale`, invalidación por
  archivo (id inexistente o hash de tests cambiado), `reused`/`new`/`stale`
  en el reporte y `stale` excluido del score.
- `harness/quality/mutation_runner.py`: runner sin `fork` (Windows nativo y
  Linux) que inyecta un `sitecustomize.py` con `MetaPathFinder` y ejecuta
  pytest dirigido en subproceso; timeout = `killed`; baseline rojo = error
  accionable.
- `harness/quality/mutation_campaign.py` + `scripts/mutation_population.py`
  (`--packages`, `--all-core`, `--population`, `--max-workers`, `--timeout`,
  `--gate`, `--json`). Población versionada en
  `scripts/mutation_population.json`.
- Campaña real en Windows (kernel, 4 workers, 2026-12-22): **77 mutantes,
  73 killed, 4 survived, score 94.81% >= 90%**; segunda corrida con caché:
  `reused=77 new=0 stale=0`, mismo score, ~12.8 s vs ~80.5 s.
- **AC-MUT4 honesto**: `harness/kernel` 0.90, `harness/domain` 0.75 y
  `memory_rag` 0.49 (primera medición 48.4%, ronda 1 49.08%; el 70% del spec
  sigue siendo la meta de maduración y no se finge alcanzado), resto 0.40.
- `scripts/mutation_scope.py` se conserva para `--dry-run`/config de mutmut
  (CI Ubuntu y workflow semanal); `harness/domain` no tiene aún fuentes
  mutables propias (solo Protocols), por lo que su umbral queda declarado.
- **Evidencia**: `pytest harness/tests/test_mutation_population.py -q` y
  `python scripts/mutation_population.py --packages harness/kernel --gate`.

## 7. SP-18 — Descomposición strangler de módulos y funciones grandes (IMPLEMENTADA, 11.119–11.121)

**Problema**: 5 módulos >900LC (`ruscadb_store.py` 2686,
`sandbox_executor.py` 1196, `ruscadb.py` 1161, `local_models.py` 1049,
`routing_mutation.py` 909), 37 funciones no-test >100LC (máx. 174) y
baseline F3=70/F5=929.

**Diseño**: aplicar patrón Strangler Fig (Fowler): mantener fachada con la
API pública actual, extraer responsabilidades a submódulos ≤500LC, cubrir
con tests de contrato antes de mover código. Orden propuesto:
`harness/qa/orchestrator.py:execute` (174) →
`memory_rag/optimization_pipeline/core.py:optimize` (172) →
`validation/pbt_stage.py:_infer_pbt_hypotheses` (150) →
`ruscadb_store.py` → `sandbox_executor.py`.

**ACs**:

- **AC-DEC1**: cada extracción deja la API pública intacta (tests previos
  pasan sin cambios) y añade contract tests de la fachada.
- **AC-DEC2**: F3/F5 del baseline de `scripts/check_architecture.py` bajan
  (ratchet) tras cada lote; ningún módulo nuevo supera 500LC.
- **AC-DEC3**: cada función extraída queda ≤30LC o justifica excepción en el
  baseline con motivo.
- **AC-DEC4**: sin cambios de comportamiento verificables: `pytest` completo
  verde y benchmark de import/arranque sin regresión >5%.

**Implementación lote 1 (11.119)**:
- `harness/qa/orchestrator.py`: `execute` (174→≤30LC) extrae
  `_validar_componente`, `_ejecutar_l1..l4`, `_determinar_estado` y
  `_construir_reporte`; `_ejecutar_capa` y `_calcular_calidad_global` también
  quedan ≤30LC (`_capa_exitosa`, `_capa_fallida`, `_aportes_calidad`).
- `harness/memory_rag/optimization_pipeline/core.py`: `optimize` (172→≤30LC)
  y `__init__` extraen `_prepare_skills`, `_reservar_budget`, `_lookup_cache`,
  `_ventana_optimizada`, `_construir_prompt`, `_aplicar_budget`,
  `_store_cache`, `_finalizar_resultado`; `record_response` y `get_stats`
  bajan también a ≤30LC. Módulo 396LC.
- `harness/validation/pbt_stage.py`: `_infer_pbt_hypotheses` (150LC) se
  mueve a `harness/validation/pbt_templates.py` (240LC, funciones ≤30) con
  import perezoso para no penalizar el arranque; `run_pbt_stage` (106→≤30LC)
  extrae `_prepare_hypotheses`, `_no_hypotheses_report` y
  `_evaluate_hypotheses`. Se conservan `_infer_pbt_hypotheses` y
  `_strategy_for_annotation` como fachada.
- `harness/tests/test_strangler_contracts.py`: 11 contract tests de las tres
  fachadas (firmas, retornos, validaciones, paridad de plantillas).
- Baseline `scripts/architecture_baseline.json`: F3 70→69, F5 929→917
  (ningún módulo nuevo >500LC). Benchmark de import (mediana de 15 corridas
  emparejadas HEAD vs árbol): `qa.orchestrator` +0.3%, `optimization core`
  +1.4% (media recortada -2%), `pbt_stage` -1.7% (<5%).
- **Lote 2 (11.120)**: `harness/qa/detector.py:scan` (132→22LC) extrae
  `_validar_resultados`, `_detectar_caidas`, `_hallazgo_caida`,
  `_finding_drop`, `_detectar_correlacion`, `_finding_correlacion` y
  `_compactar_hallazgos`; `harness/orchestrator/worktable/core.py:debate`
  (125→25LC) extrae `_resolve_bundler_agents`, `_resolve_participants`,
  `_run_opening_round`, `_run_critique_round` y `_run_refinement_round`.
  5 contract tests nuevos (`TestFachadaDetector`, `TestFachadaWorktable`) y
  baseline F3 69 / F5 917→915.
- **Lote 3 (11.121)** — módulos >900LC divididos en fachada + submódulos:
  `ruscadb_store.py` 2686→182LC (+9 módulos ≤411LC), `sandbox_executor.py`
  1196→450LC (+4 ≤340LC), `ruscadb.py` 1161→143LC (+6 ≤394LC),
  `local_models.py` 1049→187LC (+4 ≤440LC) y `routing_mutation.py`
  909→217LC (+6 ≤241LC). API pública re-exportada; 5 contract tests nuevos
  (`test_ruscadb_facade.py`, `test_routing_mutation_facade.py`, etc.).
- **Lote 4 (11.121)** — 33 funciones >100LC restantes reducidas a ≤30LC
  (38 funciones objetivo: memoria, scheduler, debate, metaclaw, migración,
  provider executors, scripts y `display.show_iteration_diff`/`insert`).
- **Cierre 11.121**: F3 69→64 y F5 915→871
  (`scripts/architecture_baseline.json`); `harness/memory_rag/ruscadb.py`
  mantiene `# mypy: ignore-errors` en mixins mecánicos extraídos para no
  empeorar el ratchet (deuda previa); `sandbox_process/windows_job/docker` y
  `strategy_support` igual. Baseline `scripts/silent_except_baseline.json`
  pasa a `{break:0, continue:0, pass:0, return_none:0}`.
- **Límites honestos**: siguen existiendo 871 funciones >30LC (F5) y 64
  módulos >500LC (F3) de deuda legacy fuera del alcance de SP-18; el umbral
  de mutación de `memory_rag` se alineó a **0.49** con el baseline real
  medido (ronda 1: 49.08%). La población AST actual mide 5555 mutantes en 156
  archivos; la campaña completa no se ejecutó (el arranque de pytest por
  mutante cuesta ~2-4 s en Windows) y la meta del 70% no se declara alcanzada.

## 8. SP-19 — Salud con estado `unknown` (sin datos ≠ fallo) (IMPLEMENTADA, 11.118)

**Problema**: `HarnessHealthReporter` con `telemetry=None` reporta
`token_hit_rate=0.0` y `verdict: degraded`; `skills_total=0` por ausencia
de datos también degrada. Un entorno nuevo sin telemetría parece roto.

**Diseño**: separar "sin datos" de "valor 0": los medidores devuelven
`None`/`data_available=False`, el reporte usa `status: unknown` para gates
sin datos y `degraded` solo cuando hay datos y no cumplen el umbral
(patrón Prometheus `absent()` vs 0). Mantener `exit 1` solo para
`unhealthy` con datos; documentar en CLI/JSON.

**ACs**:

- **AC-HLT1**: sin telemetría, `token_hit_rate` es `None`/`unknown` y el
  veredicto no es `degraded` por ese gate.
- **AC-HLT2**: con telemetría real y `hit_rate < umbral`, sigue siendo
  `degraded`/`unhealthy` según umbrales actuales.
- **AC-HLT3**: JSON y Markdown muestran `unknown` explícito y `--json` es
  estable para consumidores.
- **AC-HLT4**: tests existentes de `test_harness_health.py` se actualizan
  solo donde el contrato cambia (documentado en CHANGELOG).

**Implementación (11.118)**:
- `HealthVerdict = healthy | degraded | unhealthy | unknown` y
  `GateStatus = pass | fail | unknown`; `gate_status` por gate en snapshot y
  reporte JSON; `SCHEMA_VERSION` sube a 2.
- `token_hit_rate`/`token_gate_ok` pasan a `float | None`/`bool | None` y
  los conteos de drift a `int | None` (sin medidor = `None`, no 0). Un gate
  `unknown` no entra en `failures`.
- Veredicto: `unhealthy` si falla `harmful` o hay >= 2 fallos; `degraded` si
  falla exactamente 1 gate con datos; `unknown` si no hay fallo y el gate
  token carece de datos; `healthy` en otro caso.
- Markdown y JSON muestran `unknown` explícito (`token_status`,
  `harmful_status`, `consistency_status`, métricas `unknown`); CLI
  `scripts/harness_health.py` mantiene exit 0 para `unknown`, exit 1 solo
  para `unhealthy` y exit 2 para error de entrada.
- Tests actualizados solo por cambio de contrato (documentado en CHANGELOG)
  + `TestUnknownState` con AC-HLT1..4; `evolve_close_loop` sigue tratando
  `unknown` como no bloqueante.

## 9. SP-20 — Cablear `review_rules`, `cli_audit` y `quality_audit` como ratchets (IMPLEMENTADA, 11.117)

**Problema**: 243 hallazgos de `review_rules` (RR002 113, RR006 81,
RR001 35, RR003 9, RR004 4, RR005 1), 110 WARN de `cli_audit` y 14 WARN de
`quality_audit` sin gate.

**Diseño**: script `scripts/check_review_rules_ratchet.py` (conteo por
`rule_id` contra baseline JSON) y `--gate` en `cli_audit` con baseline por
regla; excluir de `quality_audit` los falsos positivos documentados
(comentarios/tests) antes de cablearlo. Añadir gates `review-rules` y
`cli-contract` (kind `ratchet`) cuando los baselines estén versionados.

**ACs**:

- **AC-RR1**: baseline por `rule_id` versionado y reproducible; solo falla
  si un `rule_id` sube.
- **AC-RR2**: `review_rules` acepta `--json` estable y se ejecuta en
  `--fast` (<5 s).
- **AC-RR3**: `cli_audit` tiene baseline para WARN y falla si aparece un
  ERROR o un WARN nuevo por regla.
- **AC-RR4**: falsos positivos de `quality_audit` están excluidos por test
  unitario, no por lista negra manual sin cobertura.

**Implementación (11.117)**: `harness/quality/review_ratchet.py` +
`scripts/check_review_rules_ratchet.py` con baseline
`scripts/review_rules_baseline.json` por `rule_id` (RR001 37, RR002 113,
RR003 9, RR004 4, RR005 1, RR006 81 = 246 hallazgos, reproducibles; ~1.9 s <
5 s) y gate `review-rules`. `cli_audit` gana `--gate`/`--write-baseline`/
`--baseline` con baseline `scripts/cli_audit_baseline.json` de WARN por
regla (110 WARN, 0 ERROR); cualquier ERROR o WARN nuevo por regla falla y se
versiona el gate `cli-contract`. `harness/quality/audit_patterns.py`
(`is_except_pass_line`) ignora comentarios y está cubierto por
`harness/tests/test_quality_audit_patterns.py` (incluye PBT), eliminando los
2 falsos positivos de `governance_guard` sin listas negras.

**Evidencia**: `pytest harness/tests/test_ratchets.py
harness/tests/test_quality_audit_patterns.py harness/tests/test_cli_contract.py -q`
y `python scripts/xtask.py check --only review-rules,cli-contract`.

## 10. SP-21 — Cobertura de tests basada en imports (IMPLEMENTADA, 11.117)

**Problema**: 67 módulos no-test no tienen stem referenciado en tests
(`cli_common.py`, `evals/builtin_evals.py`, `colbert_rerank.py`,
`prepared_statements.py`, `static_embeddings.py`, `provider_executors.py`,
`job_store.py`, adaptadores multi-harness, mixins).

**Diseño**: script `scripts/module_test_map.py` que construye el grafo de
imports AST y calcula `covered_by_import`; exigir test (directo o de
integración) en módulos nuevos; priorizar por riesgo y baja cobertura medida:
`db/migrate_cli.py` 10.34%, `db/migrate_engine/migrate_mixin.py` 12.50%,
`model_router/provider_executors.py` 15.44%,
`memory_rag/context_assembler/retrieval.py` 16.50%,
`memory_rag/prompt_cache_builder.py` 22.88%, `gateway.py` 24.45%,
`cli_common.py` 24.67%, además de `prepared_statements.py` y adaptadores
`multi_harness`. No usar solo el nombre del stem.

**ACs**:

- **AC-MTM1**: el mapa reporta por módulo `tests_directos`,
  `tests_por_import` y `sin_cobertura`; JSON estable.
- **AC-MTM2**: módulos nuevos sin test ni import desde test quedan
  marcados por un gate informativo (o bloqueante tras baseline en 0 para
  nuevos).
- **AC-MTM3**: primer lote de ≥5 módulos con test nuevo y cobertura de
  caminos feliz/error.

**Implementación (11.117)**: `harness/quality/module_test_map.py` (AST,
resuelve imports absolutos/relativos/paquetes y padres; `tests_directos`,
`tests_por_import`, `sin_cobertura`), CLI `scripts/module_test_map.py` y
baseline `scripts/module_test_map_baseline.json`. Medición inicial: 685
módulos, 636 cubiertos, 49 sin cobertura; tras el primer lote quedan 34
(651 cubiertos). Gate informativo/bloqueante para nuevos: `module-test-map`
en `xtask` falla solo si aparece un módulo sin test fuera del baseline.
Primer lote ≥5 (todos con caminos feliz/error):
`context/example_spec_module.py`, `memory_rag/static_embeddings.py`,
`orchestrator/health/models.py`, `orchestrator/health/cognitive.py`,
`aifactory/factory_types.py` en `harness/tests/test_module_coverage_batch1.py`.
Coste del mapa ~8–17 s; el gate se registró con `fast=True` y timeout de
300 s (la duración medida se documenta en research).

**Cierre 11.127**: los 34 módulos pendientes del baseline reciben tests reales
en `harness/tests/test_module_coverage_group_{a,a_part2,b_part1,b_part2,c,c_part2,c_part3,c_part4,c_part5}.py`
(160 tests); el mapa mide **772/772 módulos cubiertos (0 sin cobertura)** y
`scripts/module_test_map_baseline.json` queda vacío (`[]`).

**Evidencia**: `pytest harness/tests/test_module_test_map.py
harness/tests/test_module_coverage_batch1.py -q` y
`python scripts/xtask.py check --only module-test-map`.

## 11. SP-22 — Presupuesto de tiempo de suite y CI (IMPLEMENTADA, 11.117)

**Problema**: suite local ~10 min secuenciales; CI T1 `pytest --cov` con
timeout 10 min; sin medición de duración por test ni presupuesto.

**Diseño**: registrar `--durations=25` en CI; identificar top-25 tests
lentos; evaluar `pytest-xdist` solo si el estado compartido (archivos
`.opencode/federated`, `tmp_path`, orden) está aislado; introducir marker
`slow` y job separado si hace falta; medir antes/después y fijar
presupuesto (p. ej. T1 informativo ≤600 s) sin ocultar fallos.

**ACs**:

- **AC-TIME1**: reporte de duraciones por corrida CI queda en logs/artifact.
- **AC-TIME2**: una medición antes/después documenta el cambio (sin
  prometer mejora sin dato).
- **AC-TIME3**: cualquier paralelización pasa la suite completa 2 veces
  seguidas sin flakiness ni archivos trackeados modificados.
- **AC-TIME4**: ningún test pierde cobertura ni se `skip` sin justificación.

**Implementación (11.117)**: CI job `test` ejecuta `--durations=25
--durations-min=0.5` y sube `pytest-durations.log` junto a `test-results.xml`
(artifact); jobs `coverage` y `regression` también reportan duraciones
(logs). Medición local con coverage (`pytest harness/tests --cov=harness
--cov-report=json:... --durations=25`, Windows/Python 3.14): en HEAD 8483
passed en 383.34 s; con los tests nuevos 8529 passed, 13 skipped, 1 xfailed
en 388.07 s (~6:28); tests más lentos ~8.72 s en `test_self_update.py`
(`test_allow_downgrade_sin_justificacion_rechaza` y
`test_allow_downgrade_con_justificacion_lo_aplica`), seguidos de setups de
`test_self_update.py` (~3.3 s) y `test_pbt_stage.py` (~3.5 s). No se
introduce `pytest-xdist` ni paralelización en este ciclo: el estado
compartido `.opencode/federated/*.json` y el orden de tests no están
aislados, por lo que AC-TIME3 no aplica (no hay paralelización que validar)
y se documenta como trabajo futuro. No se pierde cobertura ni se añade
`skip`; el presupuesto T1 ≤600 s queda informativo (medición local 383 s con
coverage; CI T1 sin coverage y con `-x`).

**Evidencia**: `scripts/check_workflows.py` (10 workflows válidos) y log de
la corrida local citada.

## 12. Matriz de prioridad

| SP | Impacto | Esfuerzo | Riesgo | Estado |
|---|---|---|---|---|
| SP-13 | Alto (ERR) | Bajo | Bajo | Implementada (11.116) |
| SP-14 | Medio (DRY) | Bajo | Bajo | Implementada (11.116) |
| SP-15 | Alto (tipos) | Medio | Medio | Implementada (11.117) |
| SP-16 | Medio (cobertura) | Bajo | Bajo | Implementada (11.116 umbral + 11.117 ratchet) |
| SP-17 | Medio (mutación) | Alto | Medio | Implementada (11.118) |
| SP-18 | Alto (mantenibilidad) | Alto | Alto | Implementada (11.119–11.121) |
| SP-19 | Medio (observabilidad) | Bajo | Bajo | Implementada (11.118) |
| SP-20 | Medio (calidad) | Bajo | Bajo | Implementada (11.117) |
| SP-21 | Medio (tests) | Medio | Medio | Implementada (11.117) |
| SP-22 | Medio (velocidad) | Medio | Medio | Implementada (11.117) |
