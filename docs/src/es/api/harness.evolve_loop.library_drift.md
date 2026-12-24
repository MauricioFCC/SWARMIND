<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.library_drift`

Library Drift — retiro por OUTCOME de skill libraries auto-evolutivas.

## `DriftPolicy`

Politica inmutable de retiro por outcome (Library Drift).

### `from\_env() -> DriftPolicy`

Construye la politica desde el entorno (defaults seguros).

**Retorna:** ``DriftPolicy`` con los overrides presentes.

**Lanza:**

- `ValueError`: Si los valores del entorno violan la validacion.

## `DriftVerdict`

Veredicto inmutable de drift para una skill.

## `LibraryDriftManager`

Gestiona el retiro por outcome de la libreria de skills (Library Drift).

### `record\_outcome(skill\_name: str, \*, success: bool, used: bool = True) -> None`

Registra el outcome real de una skill en el tracker (best-effort).

**Parámetros:**

- `skill\_name`: Nombre del skill cuyo outcome se registra.
- `success`: ``True`` si la trayectoria que uso el skill fue correcta.
- `used`: ``True`` si el skill fue efectivamente recuperado/invocado.

### `evaluate(skill\_name: str) -> DriftVerdict`

Evalua la skill contra la politica de drift (protect/retire/keep).

**Parámetros:**

- `skill\_name`: Nombre del skill a evaluar.

**Retorna:** El ``DriftVerdict`` con la decision y su motivo.

### `sweep() -> list[DriftVerdict]`

Evalua todas las skills y retira las que la politica marca ``retire``.

**Retorna:** Los ``DriftVerdict`` del universo evaluado ANTES del retiro.

### `report() -> dict[str, int]`

Resume el estado de la libreria segun la politica de drift.

**Retorna:** Dict con ``total``, ``protected``, ``keep``, ``retired`` y

**Retorna:** ``cap\_exceeded``.
