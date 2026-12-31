<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.routing_mutation_safety`

routing\_mutation\_safety.py — Gate de seguridad y allowlist de routing.

### `build\_semantic\_neighbors() -> dict[str, tuple[str, ...]]`

Vecinos semanticos por skill/agente reutilizando registros existentes.

**Retorna:** Mapa nombre -> tupla ordenada de vecinos (determinista).

### `default\_allowlist() -> SafetyAllowlist`

Allowlist por defecto desde los registros reales del repo.

**Retorna:** SafetyAllowlist con skills registradas (``SKILL\_TO\_AGENT`` +

**Retorna:** ``DOMAIN\_SKILLS``) y agentes de ``.opencode/agents``.

### `is\_safe(genome: RoutingGenome, \*, allowlist: SafetyAllowlist) -> tuple[bool, str]`

Valida el genoma contra allowlist y marcadores prohibidos.

**Parámetros:**

- `genome`: Genoma a validar.
- `allowlist`: Skills/agentes permitidos y marcadores prohibidos.

**Retorna:** ``(True, SAFE\_REASON)`` si es seguro; ``(False, motivo)`` con WHAT+WHY+

**Retorna:** WHERE si viola allowlist o toca acciones irreversibles/secretos.
