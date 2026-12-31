# Spec — Suite de evidencia del harness (SP-02…SP-12)

> Estado: **implementada a nivel de librería** (2026-12-18, ciclo 11.114).
> Dueños: `harness/evals/`, `harness/orchestrator/`, `harness/observability/`,
> `harness/evolve_loop/`, `harness/security/`, `scripts/supply_chain.py`.
> Research: `docs/research/frontier-2026-12-18-harness-evidence.md`.

## 1. Objetivo

Cerrar las specs pendientes de la mesa adversarial (SP-02…SP-12) con
componentes deterministas, testeables y sin presupuesto externo. La ejecución
real contra modelos/OS/contenedores queda como adaptador inyectado o paso CI.

## 2. SP-02 — Locked bench

`harness/evals/locked_bench.py`: `BenchTask`, `run_bench(tasks, executor,
trials, card_id)` con IC95% de Wilson, `wilson_interval`, `make_demo_tasks`
(50 tareas), `load_tasks` (JSONL), `verify_report`.

- **AC-LB1**: 5 tareas × 3 trials con ejecutor siempre-True → `passed=15`,
  `pass_rate=1.0`, `card_id` preservado.
- **AC-LB2**: el IC de Wilson contiene siempre la proporción empírica (PBT).
- **AC-LB3**: entradas inválidas (vacío, ids duplicados, trials<1) lanzan
  `ValueError`; un reporte manipulado se detecta con `verify_report`.
- **Alcance**: el ejecutor real (LLM/contenedor) es externo; sin él el banco
  corre con ejecutor determinista offline.

## 3. SP-03 — Iso-presupuesto

`harness/evals/iso_budget.py`: `Budget`, `BudgetSpend`, `BudgetMeter`,
`allocate_iso`, `compare_iso`, `fits`, `remaining`.

- **AC-IB1**: `BudgetMeter.charge` bloquea con `BudgetExceeded` sin mutar el
  consumo cuando excede tokens, tool calls o coste.
- **AC-IB2**: `compare_iso` devuelve `valid=False` si cualquier brazo excede
  el presupuesto común; si no, `delta_pp` y `tokens_ratio`.
- **AC-IB3**: todos los brazos reciben el mismo `Budget` (`allocate_iso`).

## 4. SP-04 — Sandbox de capacidades

`harness/orchestrator/capability_sandbox.py`: `TaskCapabilities`, `Action`,
`CapabilitySandbox.check/enforce` con journal de auditoría.

- **AC-CS1**: lectura/escritura solo dentro de `read_paths`/`write_paths`;
  `..` y rutas externas denegadas (deny-by-default).
- **AC-CS2**: `exec` solo para binarios en `allowed_commands` y sin
  metacaracteres de shell; red denegada salvo `network=True`; env solo lista
  `allowed_env`.
- **AC-CS3**: `enforce` lanza `PermissionError` con WHAT+WHY+WHERE y cada
  decisión queda en `audit_log`.
- **Límite**: aislamiento de política en proceso; no es sandbox de SO
  (job objects/WSL2) — adaptador pendiente fuera de este ciclo.

## 5. SP-05 — Ablación y `swarmind-lite`

`harness/evals/ablation.py`: `HarnessProfile`, `FULL_PROFILE`,
`LITE_PROFILE` (`swarmind-lite`), `drop_component`, `ablation_matrix`,
`run_ablation`, `marginal_loss_pp`.

- **AC-AB1**: `LITE_PROFILE` no activa ningún componente; la matriz cubre los
  5 componentes (`memory`, `verification`, `skills`, `router`, `delegation`).
- **AC-AB2**: `run_ablation` calcula `delta_pp` frente al primer perfil y
  `marginal_loss_pp("memory")` refleja la caída al apagarlo.
- **AC-AB3**: entradas inválidas y componentes desconocidos fallan.

## 6. SP-06 — Handoff longrun

`harness/orchestrator/longrun_handoff.py`: `HandoffState`, `HandoffItem`,
`build_handoff`, `validate_handoff`, `advance_handoff`, `write_handoff`,
`load_handoff`, `compact_handoff`.

- **AC-LH1**: `context_digest` sha256 canónico; validación detecta schema,
  ids duplicados, estado inválido, `done` sin evidencia y digest alterado.
- **AC-LH2**: `advance_handoff` actualiza ítem, evidencia opcional,
  `next_action` y `iteration`, cambiando el digest.
- **AC-LH3**: round-trip JSON y `compact_handoff` respeta `max_chars`
  conservando siguiente acción y bloqueados.

## 7. SP-07 — Evaluador separado

`harness/evals/independent_evaluator.py`: `Claim`, `Verdict`,
`EvaluationReport`, `evaluate_claim`, `evaluate_all` con checks `equals`,
`contains`, `nonzero`, `present`, `digest`.

- **AC-IE1**: cada check determina passed/fail con evidencia observable.
- **AC-IE2**: `self_report` nunca influye en el veredicto.
- **AC-IE3**: falta de evidencia, check desconocido y `claim_id` duplicado
  se detectan; `ok` exige ≥1 claim y todos verdes.

## 8. SP-08 — Routing medido

`harness/observability/usage_meter.py`: `UsageEvent`, `ModelUsage`,
`UsageMeter.record/totals/per_model/calibration_ratio/route/report`.

- **AC-UM1**: consumo real por proveedor/modelo, validación de negativos y
  ratio real/estimado.
- **AC-UM2**: `route` elige el modelo medido más barato cuyo consumo medio
  quepa en `budget_tokens`; si no hay mediciones explora el primer candidato;
  si todos los medidos exceden y no hay sin medir devuelve `None`.

## 9. SP-10 — Skills lift con IC

`harness/evals/skill_lift_ci.py`: `analyze_pairs(skill, pairs, z=1.96)`
con varianza pareada de las diferencias (n10/n01).

- **AC-SL1**: `(True, False)` puros → +100 pp, `useful`; `(False, True)`
  puros → −100 pp, `harmful`; ruido simétrico → `neutral`.
- **AC-SL2**: más pares con el mismo delta reducen el ancho del IC95%.
- **AC-SL3**: pares vacíos, no booleanos o `z<=0` lanzan `ValueError`.

## 10. SP-11 — Memoria ACE sleep-time

`harness/evolve_loop/sleep_time.py`: `MemoryEntry`, `SleepPolicy`,
`SleepReport`, `consolidate`, `dedupe_entries`, `playbook_block`.

- **AC-SM1**: dedupe por Jaccard ≥ umbral fusiona entradas sumando usos y
  tags; descarta baja utilidad/antigüedad; orden determinista.
- **AC-SM2**: respeta `max_entries` y `max_chars` conservando mayor utilidad
  (PBT); `playbook_block` nunca excede `max_chars`.
- **AC-SM3**: ids duplicados, entradas o política inválidas fallan.

## 11. SP-12 — Supply chain

`harness/security/supply_chain.py` + `scripts/supply_chain.py`:
`build_sbom`, `verify_sbom`, `hash_file`, `build_manifest`, `verify_manifest`,
`attestation_digest`, `forbidden_binaries`, `write_json`, `load_json`.

- **AC-SC1**: SBOM determinista (pyproject + `uv.lock` ordenados, sin
  timestamp) y validador de schema.
- **AC-SC2**: manifiesto sha256 en streaming; verificación detecta archivo
  modificado, faltante, digest alterado y ruta insegura.
- **AC-SC3**: `forbidden_binaries` detecta `.dll/.so/.exe/.pyd/...` e ignora
  `.venv`/`__pycache__`; CLI `--sbom/--manifest/--verify/--check-binaries`
  con exit 0/1/2.

## 12. Complejidad y no aplicado

- Bench/ablación: O(|tareas| × trials × |perfiles|); Wilson O(1); SBOM O(n);
  hash O(bytes) con memoria O(1); dedupe O(n²) sobre tokens acotados.
- No aplicado: ejecución real contra modelos/CI con presupuesto (SP-02/03/05/
  10 como adaptador), sandbox de kernel en Windows (SP-04), proxy de tokens
  del proveedor (SP-08) y firma/attestation en GitHub Actions (SP-12).
