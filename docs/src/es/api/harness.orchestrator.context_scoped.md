<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.context_scoped`

Scoped Context Spawn — Aislamiento de contexto por sesion con herencia.

## `ScopedContext`

Contexto aislado con herencia jerarquica.

### `spawn(name: str) -> ScopedContext`

Crear un contexto hijo que hereda del padre.

**Parámetros:**

- `name`: Nombre del nuevo contexto.

**Retorna:** Nuevo ScopedContext con este como padre.

### `get(key: str, default: Any = None, inherit: bool = False) -> Any`

Obtener valor de una clave.

**Parámetros:**

- `key`: Clave a buscar.
- `default`: Valor por defecto.
- `inherit`: Si True, busca tambien en padres.

**Retorna:** Valor de la clave o default si no existe.

### `set(key: str, value: Any) -> None`

Establecer valor (solo en este contexto, no propaga).

### `snapshot() -> dict[str, Any]`

Tomar snapshot completo (propio + herencia plana).
