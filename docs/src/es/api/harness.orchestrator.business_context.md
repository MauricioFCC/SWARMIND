<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.business_context`

Business Context — Glosario y contexto de negocio para agentes.

## `BusinessTerm`

Termino de negocio con su definicion y contexto industrial.

## `BusinessContext`

Glosario de terminos de negocio para enriquecer prompts de agentes.

### `set\_industry(industry: str) -> None`

Establece la industria activa para el enriquecimiento de prompts.

### `get\_industry() -> str`

Retorna la industria activa actual.

### `add\_term(term: str, definition: str, industry: str = 'general', aliases: list[str] \| None = None) -> None`

Agrega un nuevo termino al glosario.

### `get\_definition(term: str) -> str \| None`

Obtiene la definicion de un termino.

### `get\_term(term: str) -> BusinessTerm \| None`

Obtiene el objeto BusinessTerm completo.

### `enrich\_prompt(prompt: str) -> str`

Agrega definiciones de terminos encontrados en el prompt.

### `list\_terms(industry: str \| None = None) -> list[BusinessTerm]`

Lista los terminos registrados, opcionalmente filtrados por industria.

### `remove\_term(term: str) -> bool`

Elimina un termino del glosario.
