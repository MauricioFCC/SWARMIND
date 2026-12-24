<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.evidence_search`

evidence\_search.py — BUSEV: busqueda de evidencia con estrategias en paralelo (ADR-0087).

## `EvidenceRow`

Fila de evidencia de una estrategia.

## `EvidenceMatrix`

Matriz converge/condiciona de la busqueda.

### `evidence\_search(question: str, strategies: dict[str, Callable[[str], list[dict]]], escalate: bool = False) -> EvidenceMatrix`

Ejecuta estrategias ciegas en paralelo y arma la matriz.

### `escalated(escalate: bool, names: list[str]) -> bool`

True si se justifica escalar a 4 estrategias.
