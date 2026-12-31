<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.options_fingerprint`

options\_fingerprint.py — Fingerprint canonico de opciones de generacion.

## `GenerationOptions`

Opciones inmutables para una llamada de generacion.

### `options\_fingerprint(options: GenerationOptions) -> str`

Calcula el fingerprint SHA-256 de un conjunto de opciones.

**Parámetros:**

- `options`: Opciones de generacion a resumir.

**Retorna:** Hash SHA-256 en hexadecimal (``FINGERPRINT\_HEX\_LEN`` caracteres).

### `deterministic\_options(model: str, num\_ctx: int, \*\*kw: object) -> GenerationOptions`

Construye opciones deterministas (temperatura 0 y semilla fija).

**Parámetros:**

- `model`: Identificador del modelo.
- `num\_ctx`: Tamano de la ventana de contexto en tokens.
- `\*\*kw`: Otros campos de :class:`GenerationOptions` (top\_p, keep\_alive,
system\_prompt, adapter).

**Retorna:** ``GenerationOptions`` con ``temperature=DETERMINISTIC\_TEMPERATURE`` y

**Retorna:** ``seed=DETERMINISTIC\_SEED`` forzados.

**Lanza:**

- `TypeError`: Si ``kw`` contiene claves desconocidas para la dataclass.

### `should\_be\_deterministic(kind: str) -> bool`

Indica si un tipo de salida exige generacion determinista.

**Parámetros:**

- `kind`: Tipo de salida esperada (p. ej. ``"json"``).

**Retorna:** ``True`` si ``kind`` esta en ``DETERMINISTIC\_OUTPUT\_KINDS``.
