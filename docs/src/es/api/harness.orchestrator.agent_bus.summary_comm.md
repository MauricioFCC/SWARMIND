<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.agent_bus.summary_comm`

Summary-based communication (frontier: arXiv:2607.27942) sobre RuscaDB.

## `SummaryCommunication`

Comunicacion basada en resumenes sobre RuscaDB (token-efficient).

### `store\_summary(agent: str, summary: str, metadata: dict[str, Any] \| None = None) -> str`

Almacena un resumen compacto de un mensaje/agente.

### `retrieve\_relevant(query: str, top\_k: int = 5) -> list[dict[str, Any]]`

Recupera resumenes relevantes via FTS (MATCH/BM25).

### `compact\_context(query: str, top\_k: int = 5) -> str`

Genera contexto compacto (solo resumenes relevantes) para un agente.
