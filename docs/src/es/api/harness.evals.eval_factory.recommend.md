<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.eval_factory.recommend`

Recomendaciones accionables del framework de evaluacion.

### `get\_recommendations(report: EvalReport) -> list[str]`

Extrae y retorna las recomendaciones de un reporte ya generado.

**Parámetros:**

- `report`: Reporte de evaluacion del cual extraer recomendaciones.

**Retorna:** Lista de cadenas con recomendaciones accionables.

**Lanza:**

- `TypeError`: Si report no es una instancia de EvalReport.
