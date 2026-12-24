<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.reanchor`

reanchor.py — Re-anclaje post-compaction (ADR-0070, frontera 2026).

### `build\_reanchor(principles: str, agent: str, skills: tuple[str, ...], task: str) -> str`

Renderiza el bloque condensado de re-anclaje post-compaction.

### `compact\_with\_reanchor(session\_text: str, principles: str, agent: str, skills: tuple[str, ...], task: str, budget\_ratio: float = SESSION\_BUDGET\_RATIO) -> tuple[str, str]`

Compacta la sesion y antepon el bloque de re-anclaje (SC-aware).
