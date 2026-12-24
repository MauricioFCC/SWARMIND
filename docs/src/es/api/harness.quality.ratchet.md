<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.ratchet`

Utilidades comunes de ratchets (deuda que solo puede bajar).

### `load\_counts(path: Path) -> dict[str, int]`

Lee un baseline JSON de conteos enteros.

**Parámetros:**

- `path`: Ruta del archivo de baseline.

**Retorna:** Mapa clave -> conteo; vacio si el archivo no existe o es invalido.

### `write\_counts(path: Path, counts: Mapping[str, int]) -> None`

Escribe un baseline JSON de conteos de forma determinista.

**Parámetros:**

- `path`: Ruta de salida.
- `counts`: Conteos a persistir.

### `evaluate\_increase(counts: Mapping[str, int], baseline: Mapping[str, int], \*, label: str = '') -> list[str]`

Compara conteos contra el baseline y reporta solo subidas.

**Parámetros:**

- `counts`: Conteos actuales por clave.
- `baseline`: Conteos aceptados por clave.
- `label`: Prefijo opcional para los fallos.

**Retorna:** Fallos legibles ``clave: baseline -> actual (+delta)``; vacio si no

**Retorna:** hay incrementos. Un tipo nuevo con conteo positivo falla.
