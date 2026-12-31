# Spec - O(·) como metrica universal y catalogo de formulas

> Estado: implementada (2026-12-28, ciclo 11.133).
> Dueño: `.opencode/core/base_principles.md`,
> `.opencode/core/base_principles.min.md`,
> `.opencode/core/base_principles_full.md`,
> `harness/quality/principle_metrics.py`.
> Research: `docs/research/frontier-2026-12-28-principles-metrics-formulas.md`.

## 1. Objetivo

Verificar y cerrar el gap de `O(·)` como metrica de los principios universales
y aportar formulas matematicas aplicables a `CPD/EDV/TST/SEG/TKN/FDE/LBM` para
escribir codigo mas eficiente, barato, seguro y practico.

## 2. Diseño

- **N1 v4.3.0 (base y min):** linea `CPD` explicita `O(·) medido ANTES de
  codear`; se conservan 52 codigos, taxonomia biyectiva y presupuesto
  <=60 lineas / <=4500 chars.
- **N2 (`base_principles.md`):** seccion "Metricas y formulas universales" con:
  - `O(·)`: `f(n)=O(g(n)) <=> ∃c,n0: 0<=f(n)<=c·g(n)` para `n>=n0`;
  - `R(N)=T(2N)/T(N)` (lineal ~2, `n log n` ~2.2, cuadratico ~4; N/2N/4N);
  - Master theorem / amortizado; `ROI`, `Δquality/Δcost`; `EIP` tokens;
  - Amdahl `S(N)=1/((1-p)+p/N)`; Little `L=λW`;
  - `coverage`, `MS`, `1-(1-p)^n`, Beta posterior;
  - `Riesgo = P×I`, `ALE = ARO×SLE`, fiabilidad serie/paralelo;
  - complejidad ciclomatica `M=E-N+2P`; entropia `H=-Σp log2 p`;
  - tabla de mapeo formula -> principio universal.
- **N3 (`base_principles_full.md`):** detalle, unidades, ejemplos y
  anti-patrones de medicion; misma version 4.3.0.
- **`harness/quality/principle_metrics.py`:** funciones puras tipadas para
  `scaling_ratio`, `effective_doubling_ratio` (compartido con
  `check_complexity.py`), `is_linear_scaling`, `amdahl_speedup`, `little_law_wip`,
  `series_reliability`, `parallel_reliability`, `risk_score`,
  `annualized_loss_expectancy`, `mutation_score`, `detection_probability`,
  `shannon_entropy`, `cyclomatic_complexity`, `effective_token_cost`,
  `return_on_investment`, `pareto_improves`, `beta_posterior_mean`.
  Validacion de dominio con `ValueError` (WHAT/WHY/WHERE).

## 3. Criterios de aceptacion

- **AC-ME1:** N1 base/min contiene `O(·)` en `CPD`, 52 codigos y <=4500 chars;
  version 4.3.0 identica en base/min/full.
- **AC-ME2:** N2 define `O(·)`, `R(N)`, formulas de coste/calidad/seguridad/
  colas/entropia y tabla de mapeo a principios; N3 amplia uso/limites.
- **AC-ME3:** `pytest harness/tests/test_principle_metrics.py -q` verde con
  unit tests, PBT y edge cases; cada funcion documentada en español con
  Args/Returns/Raises y <=30 lineas.
- **AC-ME4:** tests de principios actualizados a v4.3.0 (`test_principles_*`,
  `test_docs_image`, `test_opencode_commands_contract`); sin drift N1 full/min.
- **AC-ME5:** gates `xtask` (21), docs-links/consistency, compileall y suite
  completa en verde; CHANGELOG/roadmap/MEJORAS/research/spec actualizados.

## 4. Limites

- Las formulas son modelos de decision; requieren entradas medidas o
  declaradas. `O(·)` no reemplaza el benchmark N/2N/4N.
- No se agregan dependencias (`stdlib` + tests existentes).
