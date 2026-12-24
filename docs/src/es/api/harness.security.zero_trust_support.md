<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.security.zero_trust_support`

Helpers privados de politicas e identidad para ``zero\_trust``.

### `lookup\_exact\_policy(policies: dict[str, dict[str, bool]], resource: str, action: str) -> bool \| None`

Busca una politica exacta recurso/accion.

### `lookup\_wildcard\_policy(policies: dict[str, dict[str, bool]], resource: str, action: str) -> bool \| None`

Busca politicas wildcard por recurso y wildcard global.

### `role\_allows(role\_permissions: dict[Any, set[str]], role: Any, resource: str, action: str) -> bool`

Indica si el rol concede el permiso ``recurso:accion``.

### `identity\_token\_matches(agent\_id: str, agent\_token: Any, required\_permission: str \| None) -> bool`

Valida pertenencia del token y permiso requerido del agente.
