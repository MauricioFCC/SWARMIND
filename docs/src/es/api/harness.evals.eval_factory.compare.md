<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_factory.compare`

Comparacion de reportes de evaluacion.

### `compare\_reports(before: EvalReport, after: EvalReport) -> EvalDiff`

Compara dos reportes secuenciales (before/after) y produce un EvalDiff.

**Parámetros:**

- `before`: Reporte de referencia anterior en el tiempo.
- `after`: Reporte actual o posterior.

**Retorna:** EvalDiff con las diferencias categorizadas.

**Lanza:**

- `TypeError`: Si before o after no son instancias de EvalReport.
