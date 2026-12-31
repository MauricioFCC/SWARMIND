<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.zero_trust_support`

Helpers privados de politicas e identidad para ``zero\_trust``.

### `lookup\_exact\_policy(policies: dict[str, dict[str, bool]], resource: str, action: str) -> bool \| None`

Busca una politica exacta recurso/accion.

**Parámetros:**

- `policies`: Mapa recurso -> accion -> permitido.
- `resource`: Recurso solicitado.
- `action`: Accion solicitada.

**Retorna:** Veredicto booleano o None si la regla exacta no existe.

### `lookup\_wildcard\_policy(policies: dict[str, dict[str, bool]], resource: str, action: str) -> bool \| None`

Busca politicas wildcard por recurso y wildcard global.

**Parámetros:**

- `policies`: Mapa recurso -> accion -> permitido.
- `resource`: Recurso solicitado.
- `action`: Accion solicitada.

**Retorna:** Veredicto booleano o None si ninguna regla wildcard coincide.

### `role\_allows(role\_permissions: dict[Any, set[str]], role: Any, resource: str, action: str) -> bool`

Indica si el rol concede el permiso ``recurso:accion``.

**Parámetros:**

- `role\_permissions`: Permisos por rol.
- `role`: Rol del agente.
- `resource`: Recurso solicitado.
- `action`: Accion solicitada.

**Retorna:** True si el permiso esta en el conjunto del rol.

### `identity\_token\_matches(agent\_id: str, agent\_token: Any, required\_permission: str \| None) -> bool`

Valida pertenencia del token y permiso requerido del agente.

**Parámetros:**

- `agent\_id`: ID del agente a verificar.
- `agent\_token`: Token ya validado por el gestor.
- `required\_permission`: Permiso requerido o None.

**Retorna:** True si el token pertenece al agente y cubre el permiso.
