<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.context_assembler.core`

Clase principal ``ContextAssembler`` para el paquete homonimo.

## `ContextAssembler(\_RetrievalMixin, \_TokenBudgetMixin)`

Assembles structured context for agents by fusing RAG results,

### `assemble(message: str, agent\_role: str, max\_tokens: int = 2000, domain\_filter: str \| None = None, tipo\_doc\_filter: str \| None = None) -> ContextAssembly`

Build a structured context from a user message and agent role.

**Parámetros:**

- `message`: The user's input message.
- `agent\_role`: Role identifier (e.g. ``"quant\_dev"``, ``"data\_architect"``).
- `max\_tokens`: Maximum token budget for the assembled context.
- `domain\_filter`: Optional domain to filter by.
- `tipo\_doc\_filter`: Optional doc type filter.

**Retorna:** A ``ContextAssembly`` instance.

### `assemble\_async(message: str, agent\_role: str, max\_tokens: int = 2000, domain\_filter: str \| None = None, tipo\_doc\_filter: str \| None = None) -> ContextAssembly`

Version async de assemble() con RAG y tareas en paralelo.

**Parámetros:**

- `message`: Mensaje de entrada del usuario.
- `agent\_role`: Identificador del rol.
- `max\_tokens`: Presupuesto maximo de tokens.
- `domain\_filter`: Dominio opcional.
- `tipo\_doc\_filter`: Tipo de documento opcional.

**Retorna:** Una instancia ``ContextAssembly``.
