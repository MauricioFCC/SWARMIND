<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.qa.detector`

L2 — VisualAnomalyDetector: Deteccion de anomalias visuales y de patrones.

## `AnomalyType(Enum)`

Tipologia de anomalias detectables por el pipeline L2.

## `AnomalyFinding`

Hallazgo individual de anomalia.

## `AnomalyReport`

Reporte completo de deteccion de anomalias.

## `VisualAnomalyDetector`

Detector visual de anomalias en resultados de ejecucion.

### `scan(resultados: dict[str, float], linea\_base: dict[str, float] \| None = None) -> AnomalyReport`

Ejecuta escaneo completo de anomalias sobre resultados.

### `scan\_trazas(trazas: list[str]) -> AnomalyReport`

Analiza trazas de ejecucion en busca de patrones anomalos.

**Parámetros:**

- `trazas`: Lista de lineas de traza o log.

**Retorna:** AnomalyReport con hallazgos sobre las trazas.

**Lanza:**

- `TypeError`: Si trazas no es una lista.
