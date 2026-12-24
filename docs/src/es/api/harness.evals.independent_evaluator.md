<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.independent_evaluator`

independent\_evaluator.py — evaluador independiente basado en evidencia (SP-07).

## `Claim`

Afirmación verificable emitida por un agente.

## `Verdict`

Resultado de verificar un claim.

## `EvaluationReport`

Reporte del evaluador independiente.

### `to\_dict() -> dict[str, object]`

Serializa el reporte.

### `evaluate\_claim(claim: Claim, evidence: Mapping[str, str]) -> Verdict`

Evalúa un claim contra la evidencia (ignora ``self\_report``).

### `evaluate\_all(claims: Sequence[Claim], evidence: Mapping[str, str]) -> EvaluationReport`

Evalúa una lista de claims.
