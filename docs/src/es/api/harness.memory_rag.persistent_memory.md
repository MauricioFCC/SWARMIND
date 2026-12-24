<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.persistent_memory`

PersistentMemory - Memoria cross-session tipo Engram para Swarmind.

## `MemoryEntry`

Entrada de memoria persistente.

## `PersistentMemory`

Memoria persistente cross-session.

### `store(key: str, value: Any, agent: str = 'system', session\_id: str = 'default', ttl: int = 0) -> None`

Almacenar un valor en memoria persistente.

**Parámetros:**

- `key`: Clave unica para recuperar el valor.
- `value`: Valor a almacenar (debe ser JSON-serializable).
- `agent`: Nombre del agente que almacena.
- `session\_id`: Identificador de sesion.
- `ttl`: Time-to-live en segundos. 0 = vive para siempre.

### `recall(key: str) -> Any \| None`

Recuperar un valor por clave.

**Parámetros:**

- `key`: Clave a buscar.

**Retorna:** El valor almacenado o None si no existe o expiro.

### `get\_session(session\_id: str) -> dict[str, Any]`

Recuperar todo el contexto de una sesion.

**Parámetros:**

- `session\_id`: Identificador de sesion.

**Retorna:** Dict con clave -> valor de todas las entradas de esa sesion.

### `get\_agent\_memory(agent: str) -> dict[str, Any]`

Recuperar toda la memoria de un agente.

**Parámetros:**

- `agent`: Nombre del agente.

**Retorna:** Dict con clave -> valor de todas las entradas de ese agente.

### `get\_all\_entries() -> dict[str, MemoryEntry]`

Obtener todas las entradas (para inspeccion).

**Retorna:** Dict con todas las entradas de memoria.

### `get\_stats() -> dict[str, Any]`

Estadisticas de memoria.

**Retorna:** Dict con total\_entries, sessions y agents.

### `clear() -> None`

Limpiar toda la memoria.
