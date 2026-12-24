<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.failure_registry.registry`

Failure Registry — registro estructurado de fallos (extraido de \_\_init\_\_).

## `Severity(str, Enum)`

Nivel de severidad del fallo (MAG: enum sobre int/str magicos).

## `FailureType(str, Enum)`

Categoría del fallo para agrupación y métricas.

## `CauseClass(str, Enum)`

Causa de sistema del fallo (system design, lección 3).

## `FailureRecord`

Registro inmutable de un fallo (IMM: frozen dataclass).

### `to\_dict() -> dict[str, Any]`

Serializa a dict para persistencia JSON.

### `from\_dict(data: dict[str, Any]) -> FailureRecord`

Deserializa desde dict (MAN: constructor limpio).

## `FailureRegistry`

Registry persistente de fallos para aprendizaje autónomo.

### `record(task: str, failure\_type: FailureType \| str, error\_msg: str, root\_cause: str, resolution: str, skill\_derived: str = '', severity: Severity \| str = Severity.MEDIUM, cause\_class: CauseClass \| str \| None = None, file\_path: str = '', function\_name: str = '', tags: tuple[str, ...] \| list[str] = ()) -> FailureRecord`

Registra un nuevo fallo (append-only, inmutable).

**Parámetros:**

- `task`: Descripción de la tarea que falló.
- `failure\_type`: Categoría del fallo.
- `error\_msg`: Mensaje de error original.
- `root\_cause`: Causa raíz identificada.
- `resolution`: Cómo se resolvió.
- `skill\_derived`: Nombre del skill derivado.
- `severity`: Nivel de severidad.
- `cause\_class`: Causa de sistema (hardware/software/people/ai-code).
- `file\_path`: Archivo donde ocurrió.
- `function\_name`: Función donde ocurrió.
- `tags`: Tags adicionales.

**Retorna:** El FailureRecord creado.

**Lanza:**

- `ValueError`: Si la causa no es conocida (WHAT/WHY/WHERE).

### `get\_recent(n: int = 10) -> list[FailureRecord]`

Retorna los N fallos más recientes.

**Parámetros:**

- `n`: Número de registros a retornar.

**Retorna:** Lista de FailureRecord ordenados por timestamp descendente.

### `get\_all() -> list[FailureRecord]`

Retorna todos los fallos registrados (copia defensiva).

**Retorna:** Lista de FailureRecord en orden de inserción (append-only).

### `get\_by\_type(failure\_type: FailureType \| str) -> list[FailureRecord]`

Retorna fallos de un tipo específico.

**Parámetros:**

- `failure\_type`: Tipo de fallo a filtrar.

**Retorna:** Lista de FailureRecord del tipo indicado.

### `get\_by\_severity(severity: Severity \| str) -> list[FailureRecord]`

Retorna fallos de una severidad específica.

**Parámetros:**

- `severity`: Severidad a filtrar.

**Retorna:** Lista de FailureRecord de la severidad indicada.

### `get\_unresolved() -> list[FailureRecord]`

Retorna fallos aún no resueltos (resolution == 'pending').

**Retorna:** Lista de FailureRecord sin resolver.

### `get\_skills\_derived() -> list[str]`

Retorna nombres de skills derivados de fallos (deduplicados).

**Retorna:** Lista ordenada de nombres de skills únicos.

### `stats() -> dict[str, Any]`

Estadísticas del registry para dashboards y evolve loop.

**Retorna:** Dict con conteos por tipo, severidad, skills derivados, etc.
