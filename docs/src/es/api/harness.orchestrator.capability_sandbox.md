<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.capability_sandbox`

capability\_sandbox.py — capacidades declaradas por tarea (SP-04).

## `TaskCapabilities`

Capacidades declaradas para una tarea.

## `Action`

Acción comprobada contra las capacidades.

## `CapabilityDecision`

Decisión de capacidad.

## `CapabilitySandbox`

Gate deny-by-default de capacidades con journal de auditoría.

### `check(action: Action) -> CapabilityDecision`

Evalúa una acción, la audita y devuelve la decisión.

**Parámetros:**

- `action`: Acción a evaluar.

**Retorna:** ``CapabilityDecision`` registrada en el journal.

### `enforce(action: Action) -> None`

Deniega con ``PermissionError`` si la acción no está permitida.

**Parámetros:**

- `action`: Acción a ejecutar.

**Lanza:**

- `PermissionError`: Si la capacidad no cubre la acción.
