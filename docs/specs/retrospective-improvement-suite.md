# Spec — Suite de mejora retrospectiva (SP-13…SP-22)

> Estado: **SP-13 y SP-14 implementadas** en el ciclo 11.116 (2026-12-22);
> **SP-16 implementada parcialmente** (umbral y comentario medido; ratchet
> por paquete pendiente); SP-15 y SP-17…SP-22 **especificadas** para ciclos
> siguientes.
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
  `break=1` (total 71).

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

## 4. SP-15 — Ratchet de deuda de tipos mypy por paquete (ESPECIFICADA)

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

## 5. SP-16 — Umbral de cobertura honesto y ratchet (IMPLEMENTADA PARCIAL)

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

## 6. SP-17 — Mutación long-standing con caché (ESPECIFICADA)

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

## 7. SP-18 — Descomposición strangler de módulos y funciones grandes (ESPECIFICADA)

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

## 8. SP-19 — Salud con estado `unknown` (sin datos ≠ fallo) (ESPECIFICADA)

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

## 9. SP-20 — Cablear `review_rules`, `cli_audit` y `quality_audit` como ratchets (ESPECIFICADA)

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

## 10. SP-21 — Cobertura de tests basada en imports (ESPECIFICADA)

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

## 11. SP-22 — Presupuesto de tiempo de suite y CI (ESPECIFICADA)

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

## 12. Matriz de prioridad

| SP | Impacto | Esfuerzo | Riesgo | Estado |
|---|---|---|---|---|
| SP-13 | Alto (ERR) | Bajo | Bajo | Implementada (11.116) |
| SP-14 | Medio (DRY) | Bajo | Bajo | Implementada (11.116) |
| SP-15 | Alto (tipos) | Medio | Medio | Especificada |
| SP-16 | Medio (cobertura) | Bajo | Bajo | Implementada parcial (umbral); ratchet especificado |
| SP-17 | Medio (mutación) | Alto | Medio | Especificada |
| SP-18 | Alto (mantenibilidad) | Alto | Alto | Especificada |
| SP-19 | Medio (observabilidad) | Bajo | Bajo | Especificada |
| SP-20 | Medio (calidad) | Bajo | Bajo | Especificada |
| SP-21 | Medio (tests) | Medio | Medio | Especificada |
| SP-22 | Medio (velocidad) | Medio | Medio | Especificada |
