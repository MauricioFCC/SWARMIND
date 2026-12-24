<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.resilience_governance`

Resiliencia de 3 scopes — ADR-0033 (conceptos de OmniRoute).

## `ConnectionCooldown`

Cooldown por conexion/instancia con backoff exponencial x2.

### `record\_failure(connection: str) -> None`

Registra un fallo y aplica backoff x2 con tope max\_cooldown.

### `is\_cooling\_down(connection: str) -> bool`

Indica si la conexion esta en periodo de cooldown.

### `record\_success(connection: str) -> None`

Limpia todo el estado de cooldown de la conexion.

### `get\_remaining\_seconds(connection: str) -> float`

Devuelve los segundos restantes de cooldown de la conexion.

### `active\_cooldowns() -> dict[str, float]`

Reporta los cooldowns activos en este instante.

## `ModelLockout`

Lockout por tripla (recurso, agente, modelo) con success-decay.

### `record\_failure(resource: str, agent: str, model: str) -> None`

Incrementa el contador de fallos de la tripla.

### `is\_locked(resource: str, agent: str, model: str) -> bool`

Indica si la tripla esta en lockout.

### `record\_success(resource: str, agent: str, model: str) -> None`

Aplica success-decay: divide el contador a la mitad (floor f/2).

### `active\_lockouts() -> list[tuple[str, str, str]]`

Devuelve las triplas actualmente en lockout.

## `ResilienceGovernance`

Orquesta las 3 capas de resiliencia (OmniRoute) sobre el routing.

### `record\_failure(resource: str, agent: str = '', model: str = '') -> None`

Registra un fallo en cooldown (por recurso) y lockout (por tripla).

### `record\_success(resource: str, agent: str = '', model: str = '') -> None`

Cura ambas capas: limpia el cooldown y aplica success-decay.

### `can\_proceed(resource: str, agent: str = '', model: str = '') -> bool`

Determina si una operacion puede ejecutarse para el recurso/tripla.

### `get\_circuit\_breaker(provider: str) -> CircuitBreaker`

Obtiene (o crea) el CircuitBreaker existente para un proveedor.

### `get\_status() -> dict`

Reporta el estado completo de las capas de resiliencia.
