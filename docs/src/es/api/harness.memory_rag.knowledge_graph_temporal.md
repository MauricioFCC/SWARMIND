<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_graph_temporal`

Bietemporalidad de aristas del KnowledgeGraph (Zep/Graphiti).

## `GraphTemporalMixin`

Metodos bi-temporales; requieren ``self.\_graph`` y ``\_ensure\_node``.

### `connect(source: str, target: str, relation: str, weight: float = 1.0, metadata: dict[str, Any] \| None = None, valid\_from: str \| None = None, valid\_until: str \| None = None) -> None`

Conecta nodos (idempotente en aristas activas) con validez temporal.

### `invalidate\_edge(source: str, target: str, relation: str, valid\_until: str \| None = None) -> bool`

Marca ``valid\_until``/``superseded\_at`` en aristas activas de la relacion.

### `supersede\_outgoing(source: str, relation: str \| None = None, now: str \| None = None) -> int`

Invalida aristas salientes activas (todas o de una relacion).

### `active\_view() -> Any`

Copia del grafo con solo aristas vigentes (sin ``valid\_until``).
