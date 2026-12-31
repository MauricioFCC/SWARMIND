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

**Retorna:** Dict JSON-ready.

### `evaluate\_claim(claim: Claim, evidence: Mapping[str, str]) -> Verdict`

Evalúa un claim contra la evidencia (ignora ``self\_report``).

**Parámetros:**

- `claim`: Afirmación a verificar.
- `evidence`: Mapa ref -> valor verificado por el evaluador.

**Retorna:** ``Verdict`` con passed y detalle.

### `evaluate\_all(claims: Sequence[Claim], evidence: Mapping[str, str]) -> EvaluationReport`

Evalúa una lista de claims.

**Parámetros:**

- `claims`: Claims a verificar.
- `evidence`: Evidencia verificada.

**Retorna:** ``EvaluationReport``.

**Lanza:**

- `ValueError`: Si hay ``claim\_id`` duplicados.
