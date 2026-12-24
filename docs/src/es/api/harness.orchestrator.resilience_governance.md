<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.resilience_governance`

Resiliencia de 3 scopes — ADR-0033 (conceptos de OmniRoute).

## `ConnectionCooldown`

Cooldown por conexion/instancia con backoff exponencial x2.

### `record\_failure(connection: str) -> None`

Registra un fallo y aplica backoff x2 con tope max\_cooldown.

**Parámetros:**

- `connection`: identificador de la conexion o instancia.

### `is\_cooling\_down(connection: str) -> bool`

Indica si la conexion esta en periodo de cooldown.

**Parámetros:**

- `connection`: identificador de la conexion o instancia.

**Retorna:** True si el tiempo transcurrido desde el ultimo fallo es menor

**Retorna:** al cooldown actual.

### `record\_success(connection: str) -> None`

Limpia todo el estado de cooldown de la conexion.

**Parámetros:**

- `connection`: identificador de la conexion o instancia.

### `get\_remaining\_seconds(connection: str) -> float`

Devuelve los segundos restantes de cooldown de la conexion.

**Parámetros:**

- `connection`: identificador de la conexion o instancia.

**Retorna:** Segundos restantes (>= 0); 0.0 si no hay cooldown activo.

### `active\_cooldowns() -> dict[str, float]`

Reporta los cooldowns activos en este instante.

**Retorna:** dict {connection: segundos restantes} con cooldowns activos.

## `ModelLockout`

Lockout por tripla (recurso, agente, modelo) con success-decay.

### `record\_failure(resource: str, agent: str, model: str) -> None`

Incrementa el contador de fallos de la tripla.

**Parámetros:**

- `resource`: recurso o proveedor implicado.
- `agent`: agente implicado.
- `model`: modelo implicado.

### `is\_locked(resource: str, agent: str, model: str) -> bool`

Indica si la tripla esta en lockout.

**Parámetros:**

- `resource`: recurso o proveedor implicado.
- `agent`: agente implicado.
- `model`: modelo implicado.

**Retorna:** True si el contador de la tripla alcanzo failure\_threshold.

### `record\_success(resource: str, agent: str, model: str) -> None`

Aplica success-decay: divide el contador a la mitad (floor f/2).

**Parámetros:**

- `resource`: recurso o proveedor implicado.
- `agent`: agente implicado.
- `model`: modelo implicado.

### `active\_lockouts() -> list[tuple[str, str, str]]`

Devuelve las triplas actualmente en lockout.

**Retorna:** lista de triplas (resource, agent, model) bloqueadas.

## `ResilienceGovernance`

Orquesta las 3 capas de resiliencia (OmniRoute) sobre el routing.

### `record\_failure(resource: str, agent: str = '', model: str = '') -> None`

Registra un fallo en cooldown (por recurso) y lockout (por tripla).

**Parámetros:**

- `resource`: recurso o proveedor implicado.
- `agent`: agente implicado (vacio para fallos solo de recurso).
- `model`: modelo implicado (vacio para fallos solo de recurso).

### `record\_success(resource: str, agent: str = '', model: str = '') -> None`

Cura ambas capas: limpia el cooldown y aplica success-decay.

**Parámetros:**

- `resource`: recurso o proveedor implicado.
- `agent`: agente implicado (vacio para exitos solo de recurso).
- `model`: modelo implicado (vacio para exitos solo de recurso).

### `can\_proceed(resource: str, agent: str = '', model: str = '') -> bool`

Determina si una operacion puede ejecutarse para el recurso/tripla.

**Parámetros:**

- `resource`: recurso o proveedor implicado.
- `agent`: agente implicado.
- `model`: modelo implicado.

**Retorna:** False si hay cooldown activo para el recurso O lockout activo

**Retorna:** para la tripla; True en caso contrario.

### `get\_circuit\_breaker(provider: str) -> CircuitBreaker`

Obtiene (o crea) el CircuitBreaker existente para un proveedor.

**Parámetros:**

- `provider`: identificador del proveedor de LLM.

**Retorna:** CircuitBreaker de harness.orchestrator.self\_healing.

### `get\_status() -> dict`

Reporta el estado completo de las capas de resiliencia.

**Retorna:** dict con cooldowns activos (con segundos restantes), triplas en

**Retorna:** lockout y estados de los circuit breakers por proveedor.
