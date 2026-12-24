<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.policy`

Política clean-room vs deep para operaciones de ingeniería inversa.

## `Mode(str, Enum)`

Modo de investigación.

## `PolicyViolation(PermissionError)`

La operación no está permitida en el modo actual.

### `is\_deep\_only(operation: str) -> bool`

True si ``operation`` requiere modo Deep.

### `allowed(operation: str, mode: Mode) -> bool`

Indica si la operación está permitida en el modo dado.

## `Policy`

Política de operaciones para una sesión de ingeniería inversa.

### `guard(operation: str) -> None`

Valida la operación; lanza ``PolicyViolation`` con remediación.

### `describe() -> dict[str, object]`

Resumen serializable de la política activa.
