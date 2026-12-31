<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.security_guard`

SecurityGuard - Defensa contra inyeccion de prompt y boundaries de confianza.

## `SecurityCheckResult`

Resultado de una verificacion de seguridad.

## `SecurityGuard`

Guardia de seguridad para sistemas multi-agente.

### `check\_prompt(text: str) -> SecurityCheckResult`

Verificar un prompt contra inyeccion.

**Parámetros:**

- `text`: Texto del prompt a verificar.

**Retorna:** SecurityCheckResult con el resultado.

### `check\_agent\_boundary(source\_agent: str, target\_agent: str, action: str) -> SecurityCheckResult`

Verificar boundaries de confianza entre agentes.

**Parámetros:**

- `source\_agent`: Agente origen.
- `target\_agent`: Agente destino.
- `action`: Accion solicitada.

**Retorna:** SecurityCheckResult.

### `check\_runtime(context: dict[str, Any]) -> SecurityCheckResult`

Verificaciones de seguridad en tiempo de ejecucion.

**Parámetros:**

- `context`: Contexto de ejecucion.

**Retorna:** SecurityCheckResult.

### `get\_alerts() -> list[str]`

Obtener alertas acumuladas.

### `clear\_alerts() -> None`

Limpiar alertas.
