<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.evidence_search`

evidence\_search.py — BUSEV: busqueda de evidencia con estrategias en paralelo (ADR-0087).

## `EvidenceRow`

Fila de evidencia de una estrategia.

## `EvidenceMatrix`

Matriz converge/condiciona de la busqueda.

### `evidence\_search(question: str, strategies: dict[str, Callable[[str], list[dict]]], escalate: bool = False) -> EvidenceMatrix`

Ejecuta estrategias ciegas en paralelo y arma la matriz.

**Parámetros:**

- `question`: Pregunta a investigar (no vacia).
- `strategies`: Mapa estrategia -> fn(question) -> [{id, claim,
converges}]. Orden de insercion = orden de ejecucion.
- `escalate`: True para usar las 4 estrategias.

**Retorna:** EvidenceMatrix con filas y flag de escalado.

**Lanza:**

- `ValueError`: Si la pregunta esta vacia o no hay estrategias.

### `escalated(escalate: bool, names: list[str]) -> bool`

True si se justifica escalar a 4 estrategias.

**Parámetros:**

- `escalate`: Flag del caller (contradiccion o irreversible mayor).
- `names`: Estrategias disponibles.

**Retorna:** True si escalate y hay mas de 2 estrategias.
