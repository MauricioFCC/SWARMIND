<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_user_governance.core`

MultiUserGovernance core — clase principal ``MultiUserGovernance``.

## `MultiUserGovernance(\_UsersMixin, \_PermissionsMixin)`

Sistema de gobernanza multi-usuario con execution hooks.

### `get\_summary() -> dict[str, Any]`

Obtener resumen del estado actual de la gobernanza.

**Retorna:** Dict con: total\_users, users\_by\_role, total\_permissions,

**Retorna:** audit\_entries, hooks\_configurados.

### `has\_user(username: str) -> bool`

Verificar si un usuario existe en el sistema.

**Parámetros:**

- `username`: Nombre del usuario.

**Retorna:** True si el usuario existe.

### `get\_user\_permissions(username: str) -> list[str]`

Obtener la lista de permisos de un usuario.

**Parámetros:**

- `username`: Nombre del usuario.

**Retorna:** List[str]: Permisos del usuario. Lista vacia si no existe.

### `get\_users\_by\_role(role: Role) -> list[User]`

Obtener todos los usuarios que tienen un rol especifico.

**Parámetros:**

- `role`: Rol a filtrar.

**Retorna:** List[User]: Usuarios con ese rol.
