<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.zero_trust`

Zero Trust Architecture — Seguridad institucional para Swarmind.

## `AgentRole(Enum)`

Roles de agentes en el sistema de confianza.

## `AgentIdentity`

Identidad unica de un agente en el sistema Zero Trust.

### `is\_expired() -> bool`

Verifica si la identidad ha expirado.

**Retorna:** True si la identidad esta expirada.

### `has\_permission(permission: str) -> bool`

Verifica si el agente tiene un permiso especifico.

**Parámetros:**

- `permission`: Nombre del permiso a verificar.

**Retorna:** True si el agente tiene el permiso.

## `AgentToken`

Token de autenticacion para un agente.

### `is\_valid(secret\_key: bytes) -> bool`

Verifica la validez del token contra una clave secreta.

**Parámetros:**

- `secret\_key`: Clave secreta para verificar la firma.

**Retorna:** True si el token es valido y no ha expirado.

## `ZeroTrustConfig`

Configuracion global del sistema Zero Trust.

## `TokenManager`

Gestiona la creacion, verificacion y rotacion de tokens de agente.

### `create\_token(agent\_id: str, scopes: list[str] \| None = None, ttl: int \| None = None) -> AgentToken`

Crea un nuevo token de autenticacion para un agente.

**Parámetros:**

- `agent\_id`: ID del agente.
- `scopes`: Lista de alcances del token.
- `ttl`: TTL en segundos (usa config.token\_ttl si es None).

**Retorna:** AgentToken listo para usar.

**Lanza:**

- `ValueError`: Si agent\_id es invalido o se excede max\_agents.

### `verify\_token(token\_id: str) -> AgentToken \| None`

Verifica y retorna un token si es valido.

**Parámetros:**

- `token\_id`: ID del token a verificar.

**Retorna:** AgentToken si es valido, None si no.

### `revoke\_token(token\_id: str) -> bool`

Revoca un token activo.

**Parámetros:**

- `token\_id`: ID del token a revocar.

**Retorna:** True si se revoco exitosamente.

### `rotate\_secret\_key() -> bytes`

Rota la clave secreta del sistema (invalida todos los tokens activos).

**Retorna:** Nueva clave secreta generada.

### `cleanup\_expired() -> int`

Limpia tokens expirados del registro activo.

**Retorna:** Numero de tokens eliminados.

### `active\_count() -> int`

Retorna el numero de tokens activos actualmente.

**Retorna:** Cantidad de tokens activos.

## `PolicyEngine`

Motor de politicas de acceso (mini-OPA).

### `add\_policy(resource: str, action: str, allowed: bool = True) -> None`

Agrega una politica de acceso.

**Parámetros:**

- `resource`: Recurso protegido (ej: 'harness/\*', 'docs/adr').
- `action`: Accion permitida (ej: 'read', 'write', 'execute').
- `allowed`: True si esta permitido, False si esta denegado.

### `remove\_policy(resource: str, action: str) -> bool`

Elimina una politica existente.

**Parámetros:**

- `resource`: Recurso de la politica.
- `action`: Accion de la politica.

**Retorna:** True si se elimino correctamente.

### `check\_access(resource: str, action: str, role: AgentRole \| None = None) -> bool`

Verifica si una accion esta permitida sobre un recurso.

**Parámetros:**

- `resource`: Recurso a acceder.
- `action`: Accion a realizar.
- `role`: Rol del agente (opcional).

**Retorna:** True si el acceso esta permitido.

### `set\_role\_permissions(role: AgentRole, permissions: set[str]) -> None`

Define los permisos para un rol especifico.

**Parámetros:**

- `role`: Rol del agente.
- `permissions`: Conjunto de permisos en formato 'recurso:accion'.

### `get\_role\_permissions(role: AgentRole) -> set[str]`

Retorna los permisos de un rol.

**Parámetros:**

- `role`: Rol del agente.

**Retorna:** Set de permisos del rol.

### `clear() -> None`

Limpia todas las politicas (solo testing).

### `verify\_agent\_identity(agent\_id: str, token: str, token\_manager: TokenManager, required\_permission: str \| None = None) -> bool`

Verifica la identidad completa de un agente.

**Parámetros:**

- `agent\_id`: ID del agente a verificar.
- `token`: Token de autenticacion.
- `token\_manager`: Gestor de tokens.
- `required\_permission`: Permiso requerido (opcional).

**Retorna:** True si la identidad es valida y tiene los permisos necesarios.
