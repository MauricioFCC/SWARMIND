<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.organizational_layer.models`

OrganizationalLayer models — enums y dataclasses de la capa.

## `BelbinRole(str, Enum)`

Roles de equipo según Belbin (arXiv:2607.25446 §3).

### `from\_str(value: str) -> BelbinRole`

Convierte string a BelbinRole, case-insensitive.

**Parámetros:**

- `value`: Nombre del rol (ej. ``"shaper"``, ``"IMPLEMENTER"``).

**Retorna:** BelbinRole correspondiente.

**Lanza:**

- `ValueError`: Si el string no coincide con ningún rol.

## `MintzbergCoordination(str, Enum)`

Mecanismos de coordinación de Mintzberg (arXiv:2607.25446 §3).

## `CollaborationProtocol(str, Enum)`

Protocolos de colaboración intercambiables (arXiv:2607.25446 §3).

## `RACIMatrix`

Matriz RACI para una tarea (arXiv:2607.25446 §3).

### `validate() -> None`

Valida las restricciones de la matriz RACI.

**Lanza:**

- `ValueError`: Si alguna restricción se incumple.

### `to\_dict() -> dict[str, Any]`

Convierte la matriz a diccionario serializable.

**Retorna:** Dict con claves: responsible, accountable, consulted, informed.

### `from\_dict(data: dict[str, Any]) -> RACIMatrix`

Construye RACIMatrix desde diccionario.

**Parámetros:**

- `data`: Diccionario con claves del RACI.

**Retorna:** Nueva instancia de RACIMatrix.

## `TeamSpec`

Especificación completa de una organización IMACS.

### `validate() -> list[str]`

Valida la especificación completa del equipo.

**Retorna:** Lista de mensajes de error (vacía si es válida).
