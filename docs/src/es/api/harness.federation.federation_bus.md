<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.federation.federation_bus`

federation\_bus — Activación gobernada de agentes entre proyectos (ADR-0058).

## `GovernancePolicy`

Matriz allowlist origen→destinos (deny-by-default).

### `can\_delegate(origin: str, target: str) -> bool`

Indica si origin tiene permiso de delegar hacia target.

## `AuditEntry`

Registro inmutable de una decisión/envío federado.

## `SendResult`

Resultado terminal de un envío federado.

## `FederationBus`

Bus de delegación entre proyectos con gobernanza y auditoría.

### `send\_task(task: FederatedTask) -> SendResult`

Ejecuta una tarea federada en el proyecto destino.
