<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.context_injector`

context\_injector.py — Inyeccion automatica de contexto en subtareas.

## `ContextInjector`

Inyecta recordatorio de estandares en descripciones de subtareas.

### `inject(description: str, agent\_role: str = 'builder') -> str`

Inyecta estandares en una descripcion de subtarea.

**Parámetros:**

- `description`: Descripcion original de la subtarea.
- `agent\_role`: Rol del agente (builder, scientist, guardian, etc).

**Retorna:** Descripcion con recordatorio de estandares antepuesto.

### `get\_reminder(agent\_role: str = 'builder') -> str`

Obtiene recordatorio de estandares para un rol.

**Parámetros:**

- `agent\_role`: Rol del agente.

**Retorna:** String con estandares codificados (universal + especifico).

### `estimate\_tokens(agent\_role: str = 'builder') -> int`

Estima tokens adicionales por inyeccion.

### `batch\_inject(descriptions: list[str], agent\_role: str = 'builder') -> list[str]`

Inyecta estandares en multiples descripciones.

### `validate\_docstrings(code: str, file\_path: str = '<string>') -> list[str]`

Valida que todo codigo tenga docstring ES-UTF8 completo.

**Parámetros:**

- `code`: Codigo fuente a validar.
- `file\_path`: Nombre del archivo (para reporte).

**Retorna:** Lista de strings con funciones/clases que faltan docstring.

**Retorna:** Vacia si todo cumple.
