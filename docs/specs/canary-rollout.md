# Spec — Canary de prompts y skills con decisión estadística

> Estado: **implementada** (2026-12-08, ciclo canary).
> Dueño: `harness/quality/canary.py` + `scripts/canary.py`.
> Research: `docs/research/frontier-2026-12-08-canary.md`.

## 1. Objetivo

Desplegar un cambio de prompt/skill a una fracción de sesiones, medir fallos y
decidir **promover, mantener o revertir** con una cota de confianza, sin
esperar al 100 %.

## 2. Problema

`self_update` protege el código (ff-only + journal) pero no los artefactos que
más cambian. Un prompt puede degradar la tasa de éxito sin romper tests; sin
cohortes reproducibles ni criterio estadístico, la decisión es «parece que va
bien».

## 3. Diseño

```python
class Verdict(str, Enum): PROMOTE, HOLD, ROLLBACK

def bucket(unit_id: str, salt: str = "") -> int          # 0..99, SHA-256
def assign(unit_id: str, percent: int, salt: str = "") -> bool
def wilson_bounds(failures: int, samples: int, z: float = 1.96) -> tuple[float, float]
def evaluate_stage(samples, failures, max_fail_rate, min_samples,
                   critical_failures=0) -> StageEvaluation
def evaluate_plan(stages, outcomes, ...) -> CanaryReport
```

Reglas (en orden): muestra insuficiente → HOLD; fallo crítico → ROLLBACK;
cota inferior > umbral → ROLLBACK; cota superior ≤ umbral → PROMOTE; resto HOLD.

## 4. Criterios de aceptación

- **AC-CY1** — `wilson_bounds(0, 100) ≈ (0, 0.0362)`; `(0, 0) = (0, 1)`.
- **AC-CY2** — `samples < min_samples` → HOLD.
- **AC-CY3** — `critical_failures > 0` → ROLLBACK aunque la tasa sea baja.
- **AC-CY4** — `lower > max_fail_rate` → ROLLBACK; `upper <= max_fail_rate` →
  PROMOTE; entre cotas → HOLD.
- **AC-CY5** — `bucket` determinista entre procesos y `assign` reparte
  ≈percent % (±2 puntos con 20 000 ids).
- **AC-CY6** — `evaluate_plan` se detiene en la primera etapa que no promueve y
  reporta `next_percent`.
- **AC-CY7** — CLI: exit 0 promote, 1 rollback, 3 hold, 2 uso inválido.

## 5. Propiedades (PBT)

- **P1** — determinismo de `bucket`/`assign`.
- **P2** — monotonía: si con más fallos se promueve, con menos también.
- **P3** — cotas en `[0, 1]` y `lower <= upper`.

## 6. Complejidad

O(1) por muestra; O(S) por plan (S ≤ 4). Sin red ni dependencias.

## 7. No aplicado

- **Bandit adaptativo**: requiere tráfico continuo y recompensa estable.

## 8. Cableado (2026-12-09)

- `harness/quality/canary_store.py`: JSONL append-only
  (`harness/db/canary.jsonl`) con `variant`, `stage`, `success`, `critical` y
  resumen por etapa (`samples`/`failures`/`criticals`).
- CLI: `--record success|failure|critical`, `--status` (evalúa el plan desde el
  almacén) y `--report` (resumen advisory de variantes).
- Flujo de agentes: el bloque compartido (`_shared/flujo-swarmind.md`) añade el
  paso 3 (registrar el outcome), propagado a los 26 agentes.
- `publish.py`: tras `verify`, ejecuta `canary.py --report` en modo advisory
  (nunca bloquea la publicación).

### Criterios de aceptación del cableado

- **AC-CY8** — `CanaryStore` persiste y relee JSONL; `counts` distingue
  `samples`, `failures` y `criticals`; variante vacía o etapa fuera de rango →
  `ValueError` WHAT/WHY/WHERE.
- **AC-CY9** — `--record` escribe, `--status` devuelve 0/1/3 según el plan y
  `--report` devuelve 0 incluso sin datos.
- **AC-CY10** — `publish.py` ejecuta el report y un fallo del canary no bloquea
  (advisory verificado por test).
