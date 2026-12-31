<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.feature_flags`

feature\_flags.py — Flags para trabajo incompleto (ADR-0083, trunk-based).

## `FeatureFlags`

Snapshot inmutable de feature flags.

### `from\_env() -> FeatureFlags`

Construye flags desde el entorno (`SWARMIND\_FF\_<NAME>=1`).

**Retorna:** FeatureFlags con los overrides activos (nombre en minusculas,

**Retorna:** guiones bajos convertidos a guiones).

### `is\_enabled(name: str) -> bool`

Evalua un flag (default seguro: off).

**Parámetros:**

- `name`: Nombre del flag (no vacio).

**Retorna:** True solo si esta explicitamente encendido.

**Lanza:**

- `ValueError`: Si el nombre esta vacio (WHAT+WHY+WHERE).

### `is\_enabled(name: str) -> bool`

Atajo: evalua contra flags por defecto (todo off) + entorno.

**Parámetros:**

- `name`: Nombre del flag.

**Retorna:** True si `SWARMIND\_FF\_<NAME>=1` esta activo.
