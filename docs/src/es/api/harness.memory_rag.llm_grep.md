<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.llm_grep`

llm\_grep.py — Grep frontera para LLMs: ripgrep-first, 3 capas, budget-aware.

## `GrepHit`

Hit de busqueda en formato compaction-friendly.

## `GrepBudget`

Presupuesto de busqueda (Failure-Spend Governance).

## `RouteReport`

Reporte de routing auditable (detecta misrouting semantico).

## `LexicalBackend(Protocol)`

Backend lexical (ripgrep).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Busca patron literal/regex y retorna hits.

## `StructuralBackend(Protocol)`

Backend estructural (ast-grep, opcional).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Busca patron estructural y retorna hits.

## `SemanticBackend(Protocol)`

Backend semantico (HybridRetriever existente).

### `search(query: str, top\_k: int) -> list[GrepHit]`

Busca por concepto y retorna hits.

### `is\_structural\_query(query: str) -> bool`

Detecta si la query es estructural (definiciones de codigo).

### `dedup\_hits(hits: list[GrepHit]) -> list[GrepHit]`

Elimina duplicados por (path, line) preservando orden.

### `apply\_budget(hits: list[GrepHit], budget: GrepBudget) -> list[GrepHit]`

Aplica el presupuesto max\_hits/max\_bytes a los hits.

## `RipgrepBackend`

Backend lexical con binario ``rg`` (gitignore-aware nativo).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Ejecuta ``rg --vimgrep`` y parsea hits (max top\_k).

## `NoopStructuralBackend`

Backend estructural no-op (sin binario ast-grep).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Retorna vacio documentando la ausencia del binario.

## `TgrepBackend`

Backend trigram-indexado opcional (Microsoft tgrep, Rust).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Ejecuta ``tgrep -n`` y parsea hits (max top\_k).

### `hybrid\_to\_hits\_adapter(retrieve\_fn: Callable[[str, int], list[dict]]) -> SemanticBackend`

Adapta ``HybridRetriever.retrieve`` al protocolo semantico.

## `LlmGrep`

Orquestador ripgrep-first con 3 capas y budget governance.

### `lexical\_only(root: Path, budget: GrepBudget \| None = None) -> LlmGrep`

Fabrica solo-lexical (sin dependencias semanticas).

### `search(query: str, top\_k: int = 20) -> tuple[list[GrepHit], RouteReport]`

Busca con escalado lexical→estructural→semantico.
