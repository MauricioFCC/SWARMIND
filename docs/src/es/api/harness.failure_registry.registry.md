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

### `get\_recent(n: int = 10) -> list[FailureRecord]`

Retorna los N fallos más recientes.

### `get\_all() -> list[FailureRecord]`

Retorna todos los fallos registrados (copia defensiva).

### `get\_by\_type(failure\_type: FailureType \| str) -> list[FailureRecord]`

Retorna fallos de un tipo específico.

### `get\_by\_severity(severity: Severity \| str) -> list[FailureRecord]`

Retorna fallos de una severidad específica.

### `get\_unresolved() -> list[FailureRecord]`

Retorna fallos aún no resueltos (resolution == 'pending').

### `get\_skills\_derived() -> list[str]`

Retorna nombres de skills derivados de fallos (deduplicados).

### `stats() -> dict[str, Any]`

Estadísticas del registry para dashboards y evolve loop.
