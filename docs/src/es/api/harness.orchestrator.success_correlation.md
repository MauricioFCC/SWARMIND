<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.success_correlation`

Success-Correlation Engine — Headroom "learn" (ADR-0033).

## `Lesson`

Leccion accionable derivada de una correlacion fallo->exito.

### `to\_dict() -> dict[str, str]`

Serializa la leccion a dict.

**Retorna:** Dict con category, lesson, failed\_item, succeeded\_item y

**Retorna:** source\_session.

### `to\_marker\_block() -> str`

Genera el bloque de marcadores swarmind:learn para esta leccion.

**Retorna:** Bloque con marcadores de inicio y fin y la leccion como bullet.

## `SuccessCorrelationEngine`

Motor de Success-Correlation: aprende del fallo seguido de exito.

### `learn(failed\_item: str, succeeded\_item: str, category: str = 'path\_correction', source\_session: str = '') -> Lesson`

Crea y almacena una leccion derivando el texto segun la categoria.

**Parámetros:**

- `failed\_item`: Elemento que fallo.
- `succeeded\_item`: Elemento que funciono.
- `category`: Categoria de la leccion (ver plantillas conocidas).
- `source\_session`: Sesion de origen del aprendizaje.

**Retorna:** La Lesson creada, o la existente si el par ya era conocido.

### `get\_lessons(category: str \| None = None) -> list[Lesson]`

Devuelve las lecciones almacenadas, opcionalmente filtradas.

**Parámetros:**

- `category`: Categoria para filtrar; None devuelve todas.

**Retorna:** Lista de Lesson en orden de insercion.

### `apply\_to\_context(text: str) -> str`

Inyecta las lecciones en un bloque marcado swarmind:learn.

**Parámetros:**

- `text`: Contexto del agente a enriquecer.

**Retorna:** Texto con el bloque de lecciones, sin duplicados entre llamadas.

### `from\_session\_trace(trace: list[dict]) -> list[Lesson]`

Analiza un trace de sesion y deriva lecciones path\_correction.

**Parámetros:**

- `trace`: Lista de dicts con claves 'action', 'item', 'status' y
'session'. Entradas malformadas se omiten con log.

**Retorna:** Lecciones derivadas del trace (tambien quedan almacenadas).

### `stats() -> dict`

Resume el total de lecciones por categoria.

**Retorna:** Dict con 'total' y un conteo por cada categoria presente.
