<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.reverse_engineering.canonical`

JSON canónico (RFC 8785 simplificado) y digests SHA-256.

### `canonical\_json(value: Any) -> str`

Serializa ``value`` a JSON canónico (claves ordenadas, sin espacios).

**Parámetros:**

- `value`: Valor JSON-compatible (dict, list, str, int, float, bool, None).

**Retorna:** Texto JSON canónico.

**Lanza:**

- `ValueError`: Si el valor no es JSON-compatible o contiene NaN/Infinito.

### `sha256\_hex(data: bytes) -> str`

Devuelve el SHA-256 en hexadecimal minúsculas de ``data``.

### `stable\_id(prefix: str, payload: Any) -> str`

Construye ``<prefix>\_<sha256(canonical\_json(payload))>``.

### `dumps(value: Any) -> str`

Alias legible de :func:`canonical\_json`.

### `loads(text: str) -> Any`

Carga JSON y valida que no contenga NaN/Infinito.
