<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.self_healing`

Circuit Breaker y Self-Healing Context para el Task Orchestrator.

## `CircuitBreaker`

Circuit Breaker pattern para operaciones sobre agentes.

### `record\_failure() -> None`

Registra un fallo. Abre el circuito si se excede el umbral.

### `record\_success() -> None`

Registra un éxito. Cierra/resetea el circuito.

## `SelfHealingContext`

Contexto de self-healing para una sesión activa.

### `get\_circuit\_breaker(agent: str) -> CircuitBreaker`

Obtiene (o crea) el circuit breaker para un agente.

### `record\_progress() -> None`

Registra que hubo progreso.

### `advance\_level(level: int) -> None`

Avanza a un nuevo nivel.

### `check\_timeout() -> str \| None`

Checkea timeout del nivel actual.

### `check\_stalled() -> str \| None`

Checkea si el progreso está estancado.

### `is\_critical() -> bool`

Determina si la sesión está en estado crítico.

### `to\_dict() -> dict`

_Sin docstring._
