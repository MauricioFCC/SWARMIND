<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.routing_mutation_safety`

routing\_mutation\_safety.py — Gate de seguridad y allowlist de routing.

### `build\_semantic\_neighbors() -> dict[str, tuple[str, ...]]`

Vecinos semanticos por skill/agente reutilizando registros existentes.

### `default\_allowlist() -> SafetyAllowlist`

Allowlist por defecto desde los registros reales del repo.

### `is\_safe(genome: RoutingGenome, \*, allowlist: SafetyAllowlist) -> tuple[bool, str]`

Valida el genoma contra allowlist y marcadores prohibidos.
