# Spec - Limpieza viable de limites: formulas, benchmark y skips

> Estado: implementada (2026-12-30, ciclo 11.134).
> Dueño: `harness/quality/principle_metrics.py`,
> `scripts/check_complexity.py`, `harness/tests/test_principle_metrics.py`,
> `harness/tests/test_propagation.py`, `harness/tests/test_skill_pec.py`.
> Research: `docs/research/frontier-2026-12-30-limites-cleanup-formulas-skips.md`.

## 1. Objetivo

Evaluar los limites honestos del ciclo 11.133 y aplicar solo las
adaptaciones/limpiezas viables sin debilitar la evidencia:
formulas-modelo, `O(·)` vs benchmark, stdlib puro y skips condicionales.

## 2. Diseno

- **Formulas modelo:** no se elimina el limite; se fija con test que N2/N3
  conservan `[UNVERIFIED]` y que las formulas no sustituyen benchmark.
- **O(·) / N/2N/4N:** nueva funcion pura
  `effective_doubling_ratio(times, scales=None)` en `principle_metrics.py`;
  `scripts/check_complexity.py::_effective_ratio` delega en ella (una sola
  formula, mismo contrato y baseline).
- **Stdlib puro:** test AST comprueba que `principle_metrics.py` solo importa
  modulos de `sys.stdlib_module_names` (+ `__future__`).
- **Skips:** `test_skill_pec` solo parametriza directorios con `SKILL.md`
  (excluye `.opencode/skills/auto/`, que son tarjetas generadas);
  `test_propagation` simula el symlink con monkeypatch portable. Los 7 skips
  restantes se documentan con causa real.

## 3. Criterios de aceptacion

- **AC-LC1:** `effective_doubling_ratio` devuelve 2 (lineal), 4 (cuadratico),
  1 (una escala) e `inf` (base 0); gateway `_effective_ratio` coincide.
- **AC-LC2:** PBT geometrico `times=rate**i` devuelve `rate`; AST stdlib verde.
- **AC-LC3:** `test_propagation` y `test_skill_pec` sin skips; `test_skill_contracts`
  conserva solo los 2 skips de contratos manuales curados.
- **AC-LC4:** docs/n2/n3 conservan `[UNVERIFIED]` y `N/2N/4N`; suite completa y
  gates `xtask` (21) verdes; skips totales bajan de 13 a **7**.
- **AC-LC5:** docs de cierre (CHANGELOG/roadmap/MEJORAS/ADR) actualizados.

## 4. Limites

- Las formulas siguen requiriendo entradas medidas/declaradas; `O(·)` no
  reemplaza benchmark; los 7 skips restantes dependen de Ollama local, ACL
  Windows o contratos manuales curados y no se ocultan.
