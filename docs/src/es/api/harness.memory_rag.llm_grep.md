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

**Parámetros:**

- `query`: Consulta del usuario.

**Retorna:** True si menciona construcciones estructurales.

### `dedup\_hits(hits: list[GrepHit]) -> list[GrepHit]`

Elimina duplicados por (path, line) preservando orden.

**Parámetros:**

- `hits`: Hits crudos (posibles repetidos entre capas).

**Retorna:** Hits unicos en orden de primera aparicion.

### `apply\_budget(hits: list[GrepHit], budget: GrepBudget) -> list[GrepHit]`

Aplica el presupuesto max\_hits/max\_bytes a los hits.

**Parámetros:**

- `hits`: Hits deduplicados.
- `budget`: Presupuesto de la busqueda.

**Retorna:** Hits recortados al presupuesto.

## `RipgrepBackend`

Backend lexical con binario ``rg`` (gitignore-aware nativo).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Ejecuta ``rg --vimgrep`` y parsea hits (max top\_k).

**Parámetros:**

- `pattern`: Patron regex/literal.
- `root`: Directorio raiz de busqueda.
- `top\_k`: Maximo de hits a parsear.

**Retorna:** Hits lexicales (vacio si rg no encuentra).

**Lanza:**

- `ValueError`: Si el patron esta vacio o top\_k no es positivo.
- `FileNotFoundError`: Si ``rg`` no esta instalado.

## `NoopStructuralBackend`

Backend estructural no-op (sin binario ast-grep).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Retorna vacio documentando la ausencia del binario.

**Parámetros:**

- `pattern`: Patron (ignorado).
- `root`: Raiz (ignorada).
- `top\_k`: Maximo (ignorado).

**Retorna:** Lista vacia siempre.

## `TgrepBackend`

Backend trigram-indexado opcional (Microsoft tgrep, Rust).

### `search(pattern: str, root: Path, top\_k: int) -> list[GrepHit]`

Ejecuta ``tgrep -n`` y parsea hits (max top\_k).

**Parámetros:**

- `pattern`: Patron regex/literal.
- `root`: Raiz de busqueda.
- `top\_k`: Maximo de hits.

**Retorna:** Hits parseados (vacio si tgrep no esta instalado o no matchea).

**Lanza:**

- `ValueError`: Si el patron esta vacio o top\_k no es positivo.

### `hybrid\_to\_hits\_adapter(retrieve\_fn: Callable[[str, int], list[dict]]) -> SemanticBackend`

Adapta ``HybridRetriever.retrieve`` al protocolo semantico.

**Parámetros:**

- `retrieve\_fn`: Funcion (query, top\_k) -> items con 'id'/'metadata'.

**Retorna:** Backend semantico que emite GrepHits.

## `LlmGrep`

Orquestador ripgrep-first con 3 capas y budget governance.

### `lexical\_only(root: Path, budget: GrepBudget \| None = None) -> LlmGrep`

Fabrica solo-lexical (sin dependencias semanticas).

**Parámetros:**

- `root`: Raiz de busqueda.
- `budget`: Presupuesto opcional.

**Retorna:** Instancia sin backend semantico.

### `search(query: str, top\_k: int = 20) -> tuple[list[GrepHit], RouteReport]`

Busca con escalado lexical→estructural→semantico.

**Parámetros:**

- `query`: Patron o pregunta conceptual.
- `top\_k`: Maximo de hits deseados.

**Retorna:** Tupla (hits con budget aplicado, reporte de routing).

**Lanza:**

- `ValueError`: Si la query esta vacia o top\_k no es positivo.
