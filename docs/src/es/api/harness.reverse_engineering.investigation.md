<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.investigation`

Memoria de investigación durable: brief, plan, hipótesis, hallazgos y unknowns.

## `InvestigationError(ValueError)`

Error base de la memoria de investigación.

## `StaleRevision(InvestigationError)`

La revisión enviada no coincide con la actual (actualización obsoleta).

## `UnknownEvidence(InvestigationError)`

Se citó un id de evidencia que no está en el ledger.

## `StepStatus(str, Enum)`

Estado de un paso del plan.

## `HypothesisStatus(str, Enum)`

Estado de una hipótesis.

## `UnknownStatus(str, Enum)`

Estado de una pregunta abierta.

## `Severity(str, Enum)`

Severidad de un unknown.

## `Brief`

Pregunta, propósito, objetivos, restricciones y criterio de cierre.

## `PlanStep`

Paso del plan con estado y razón.

## `Hypothesis`

Afirmación en prueba con predicción y evidencia a favor/en contra.

## `Finding`

Respuesta asentada; exige evidencia existente.

## `Unknown`

Pregunta abierta y qué la resolvería ("la ausencia no es prueba").

### `new(question: str, domain: str, severity: Severity = Severity.MEDIUM) -> Unknown`

Crea un unknown con id determinista a partir de pregunta y dominio.

## `Investigation`

Estado estructurado y revisionado de una investigación.

### `check\_revision(expected: int \| None) -> None`

Falla si ``expected`` no es la revisión actual.

### `set\_brief(brief: Brief, based\_on\_revision: int \| None = None) -> None`

Reemplaza el brief de la investigación.

### `set\_plan(steps: list[PlanStep], based\_on\_revision: int \| None = None) -> None`

Reemplaza el plan numerado.

### `add\_hypothesis(claim: str, ledger: EvidenceLedger, prediction: str \| None = None, supporting: list[str] \| None = None, contradicting: list[str] \| None = None, based\_on\_revision: int \| None = None) -> str`

Registra una hipótesis (valida la evidencia citada).

### `update\_hypothesis(hypothesis\_id: str, status: HypothesisStatus, based\_on\_revision: int \| None = None, notes: list[str] \| None = None) -> None`

Cambia el estado de una hipótesis y añade notas.

### `add\_finding(statement: str, evidence\_ids: list[str], ledger: EvidenceLedger, confidence: str = 'observed', based\_on\_revision: int \| None = None) -> str`

Registra un hallazgo; exige al menos una evidencia existente.

### `add\_unknown(unknown: Unknown, based\_on\_revision: int \| None = None) -> str`

Añade una pregunta abierta.

### `resolve\_unknown(unknown\_id: str, resolution: str, evidence\_for: list[str], ledger: EvidenceLedger, based\_on\_revision: int \| None = None) -> None`

Resuelve un unknown con resolución y evidencia a favor.

### `set\_handoff(note: str, based\_on\_revision: int \| None = None) -> None`

Reescribe la nota de handoff.

### `save(project\_dir: Path) -> None`

Persiste ``state.json`` y los Markdown de forma atómica.

**Parámetros:**

- `project\_dir`: Raíz del proyecto; se crea ``investigation/`` dentro.

### `load(project\_dir: Path) -> Investigation`

Carga ``state.json`` (investigación vacía si no existe).

### `to\_dict() -> dict[str, Any]`

Serializa el estado completo.

### `from\_dict(data: dict[str, Any]) -> Investigation`

Reconstruye el estado desde JSON.

### `render() -> dict[str, str]`

Renderiza los Markdown legibles desde el estado estructurado.
