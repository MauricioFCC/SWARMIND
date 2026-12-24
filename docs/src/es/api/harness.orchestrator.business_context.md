<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.business_context`

Business Context — Glosario y contexto de negocio para agentes.

## `BusinessTerm`

Termino de negocio con su definicion y contexto industrial.

## `BusinessContext`

Glosario de terminos de negocio para enriquecer prompts de agentes.

### `set\_industry(industry: str) -> None`

Establece la industria activa para el enriquecimiento de prompts.

**Parámetros:**

- `industry`: Nombre de la industria (ej: 'marketing', 'fintech').

**Lanza:**

- `ValueError`: Si industry es una cadena vacia.

### `get\_industry() -> str`

Retorna la industria activa actual.

**Retorna:** Nombre de la industria configurada.

### `add\_term(term: str, definition: str, industry: str = 'general', aliases: list[str] \| None = None) -> None`

Agrega un nuevo termino al glosario.

**Parámetros:**

- `term`: Nombre del termino.
- `definition`: Definicion del termino.
- `industry`: Industria asociada. Por defecto 'general'.
- `aliases`: Lista opcional de alias.

**Lanza:**

- `ValueError`: Si term o definition estan vacios.

### `get\_definition(term: str) -> str \| None`

Obtiene la definicion de un termino.

**Parámetros:**

- `term`: Termino a consultar.

**Retorna:** Definicion del termino si existe, None en caso contrario.

### `get\_term(term: str) -> BusinessTerm \| None`

Obtiene el objeto BusinessTerm completo.

**Parámetros:**

- `term`: Termino a consultar.

**Retorna:** BusinessTerm si existe, None en caso contrario.

### `enrich\_prompt(prompt: str) -> str`

Agrega definiciones de terminos encontrados en el prompt.

**Parámetros:**

- `prompt`: Texto original del prompt.

**Retorna:** Prompt enriquecido con definiciones contextuales.

### `list\_terms(industry: str \| None = None) -> list[BusinessTerm]`

Lista los terminos registrados, opcionalmente filtrados por industria.

**Parámetros:**

- `industry`: Si se especifica, filtra terminos de esa industria.
Si es None, retorna todos los terminos.

**Retorna:** Lista de BusinessTerm que cumplen el filtro.

### `remove\_term(term: str) -> bool`

Elimina un termino del glosario.

**Parámetros:**

- `term`: Termino a eliminar.

**Retorna:** True si se elimino, False si no existia.
