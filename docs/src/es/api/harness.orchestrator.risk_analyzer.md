<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.risk_analyzer`

RiskAnalyzer — Identificacion y analisis de riesgos emergentes.

## `RiskDomain(str, Enum)`

_Sin docstring._

## `RiskLevel(str, Enum)`

_Sin docstring._

## `Risk`

Representa un riesgo identificado con su dominio, nivel y medidas de mitigacion.

## `RiskAnalyzer`

Analizador de riesgos emergentes multi-dominio con registro y consulta.

### `get\_risks(domain: RiskDomain \| None = None, min\_level: RiskLevel \| None = None) -> list[Risk]`

Obtiene riesgos filtrados opcionalmente por dominio y nivel minimo.

### `add\_risk(risk: Risk) -> None`

Agrega un nuevo riesgo al analizador.

### `get\_summary() -> dict[str, Any]`

Retorna un resumen estadistico de los riesgos registrados.
