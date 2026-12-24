<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.zero_trust`

Zero Trust Architecture — Seguridad institucional para Swarmind.

## `AgentRole(Enum)`

Roles de agentes en el sistema de confianza.

## `AgentIdentity`

Identidad unica de un agente en el sistema Zero Trust.

### `is\_expired() -> bool`

Verifica si la identidad ha expirado.

### `has\_permission(permission: str) -> bool`

Verifica si el agente tiene un permiso especifico.

## `AgentToken`

Token de autenticacion para un agente.

### `is\_valid(secret\_key: bytes) -> bool`

Verifica la validez del token contra una clave secreta.

## `ZeroTrustConfig`

Configuracion global del sistema Zero Trust.

## `TokenManager`

Gestiona la creacion, verificacion y rotacion de tokens de agente.

### `create\_token(agent\_id: str, scopes: list[str] \| None = None, ttl: int \| None = None) -> AgentToken`

Crea un nuevo token de autenticacion para un agente.

### `verify\_token(token\_id: str) -> AgentToken \| None`

Verifica y retorna un token si es valido.

### `revoke\_token(token\_id: str) -> bool`

Revoca un token activo.

### `rotate\_secret\_key() -> bytes`

Rota la clave secreta del sistema (invalida todos los tokens activos).

### `cleanup\_expired() -> int`

Limpia tokens expirados del registro activo.

### `active\_count() -> int`

Retorna el numero de tokens activos actualmente.

## `PolicyEngine`

Motor de politicas de acceso (mini-OPA).

### `add\_policy(resource: str, action: str, allowed: bool = True) -> None`

Agrega una politica de acceso.

### `remove\_policy(resource: str, action: str) -> bool`

Elimina una politica existente.

### `check\_access(resource: str, action: str, role: AgentRole \| None = None) -> bool`

Verifica si una accion esta permitida sobre un recurso.

### `set\_role\_permissions(role: AgentRole, permissions: set[str]) -> None`

Define los permisos para un rol especifico.

### `get\_role\_permissions(role: AgentRole) -> set[str]`

Retorna los permisos de un rol.

### `clear() -> None`

Limpia todas las politicas (solo testing).

### `verify\_agent\_identity(agent\_id: str, token: str, token\_manager: TokenManager, required\_permission: str \| None = None) -> bool`

Verifica la identidad completa de un agente.
