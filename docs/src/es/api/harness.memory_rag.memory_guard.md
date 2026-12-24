<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.memory_guard`

Memoria compartida gobernada (PatchBoard/MemClaw/MAPLE-Guard, ADR-0039 #7).

### `load\_schemas(path: str \| Path) -> dict[str, dict[str, type]]`

Carga esquemas declarativos desde un JSON.

**Parámetros:**

- `path`: Ruta del archivo JSON.

**Retorna:** Mapeo coleccion -> schema tipado.

**Lanza:**

- `ValueError`: Si el archivo no es legible/JSON, el formato no es un dict
de dicts o un tipo declarado es desconocido (WHAT/WHY/WHERE).

### `guard\_from\_env(env: dict[str, str] \| None = None) -> MemoryGuard \| None`

Construye el write gate opt-in desde el entorno.

**Parámetros:**

- `env`: Entorno a consultar (DI/tests); ``None`` usa ``os.environ``.

**Retorna:** Guard con pass-through para colecciones sin esquema, o ``None`` si la

**Retorna:** variable no lo activa.

## `MemoryGuard`

Guarda de escritura/lectura sobre memoria compartida por agentes.

### `register\_schema(collection: str, schema: dict[str, type]) -> None`

Registra (o reemplaza) el schema de gobierno para una coleccion.

**Parámetros:**

- `collection`: Nombre de la coleccion (non-empty string).
- `schema`: dict[campo, tipo] con los campos permitidos.

**Lanza:**

- `ValueError`: Si ``collection`` es vacia o ``schema`` no es dict.

### `get\_schema(collection: str) -> dict[str, type]`

Schema efectivo de una coleccion: registrado o default minimal.

**Parámetros:**

- `collection`: Nombre de la coleccion.

**Retorna:** dict[campo, tipo] con el schema de gobierno aplicable.

### `guard\_write(collection: str, record: dict, schema: dict[str, type] \| None = None) -> dict`

Valida y limpia un record antes de escribirlo en memoria compartida.

**Parámetros:**

- `collection`: Coleccion destino.
- `record`: dict a escribir.
- `schema`: Schema override; None usa el registrado o el default.

**Retorna:** dict limpio con solo los campos permitidos.

**Lanza:**

- `ValueError`: Si el record no pasa la validacion (WHAT+WHY+WHERE).
- `TypeError`: Si ``record`` no es dict.

### `guard\_retrieval(collection: str, query: str) -> bool`

Decide si un retrieval sobre la coleccion esta permitido.

**Parámetros:**

- `collection`: Coleccion consultada.
- `query`: Texto de consulta (o JSON con contexto de origen).

**Retorna:** True si el retrieval esta permitido; False en caso contrario.

### `validate(collection: str, record: dict, schema: dict[str, type] \| None = None) -> list[str]`

Diagnostico estricto: lista todos los errores del record vs schema.

**Parámetros:**

- `collection`: Coleccion destino (informativa para el mensaje).
- `record`: dict a diagnosticar.
- `schema`: Schema override; None -> registrado o default minimal.

**Retorna:** list[str] con errores legibles; vacia si el record es valido.
