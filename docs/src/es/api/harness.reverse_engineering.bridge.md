<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.bridge`

Puente opcional al motor externo `craft-anything` (301 herramientas).

## `BridgeUnavailable(RuntimeError)`

`craft-anything-cli` no está instalado o no es ejecutable.

## `BridgeCallError(RuntimeError)`

La herramienta externa falló o devolvió una salida no interpretable.

## `BridgeResult`

Resultado de una llamada al motor externo.

## `CraftAnythingBridge`

Cliente CLI opcional para el motor `craft-anything`.

### `call(tool\_id: str, params: dict[str, object] \| None = None, mode: Mode \| None = None) -> BridgeResult`

Ejecuta ``tool\_id`` en el motor externo y devuelve la evidencia.

**Parámetros:**

- `tool\_id`: Id canónico (p. ej. ``native\_function\_pseudocode``).
- `params`: Parámetros JSON de la herramienta.
- `mode`: Modo para esta llamada (por defecto, el de la sesión).

**Retorna:** ``BridgeResult`` con el JSON devuelto y el id de evidencia.

**Lanza:**

- `BridgeUnavailable`: Si no hay binario.
- `PolicyViolation`: Si la herramienta es Deep-only en clean-room.
- `BridgeCallError`: Si la llamada falla o la salida no es JSON.
