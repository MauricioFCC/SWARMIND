<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.success_correlation`

Success-Correlation Engine — Headroom "learn" (ADR-0033).

## `Lesson`

Leccion accionable derivada de una correlacion fallo->exito.

### `to\_dict() -> dict[str, str]`

Serializa la leccion a dict.

### `to\_marker\_block() -> str`

Genera el bloque de marcadores swarmind:learn para esta leccion.

## `SuccessCorrelationEngine`

Motor de Success-Correlation: aprende del fallo seguido de exito.

### `learn(failed\_item: str, succeeded\_item: str, category: str = 'path\_correction', source\_session: str = '') -> Lesson`

Crea y almacena una leccion derivando el texto segun la categoria.

### `get\_lessons(category: str \| None = None) -> list[Lesson]`

Devuelve las lecciones almacenadas, opcionalmente filtradas.

### `apply\_to\_context(text: str) -> str`

Inyecta las lecciones en un bloque marcado swarmind:learn.

### `from\_session\_trace(trace: list[dict]) -> list[Lesson]`

Analiza un trace de sesion y deriva lecciones path\_correction.

### `stats() -> dict`

Resume el total de lecciones por categoria.
