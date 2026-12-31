<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.aifactory.lazy_loader`

Resolucion perezosa de simbolos de ``harness.aifactory``.

### `resolve\_symbol(name: str, symbol\_map: dict[str, str]) -> Any`

Resuelve e importa un simbolo desde su modulo registrado.

**Parámetros:**

- `name`: Nombre del simbolo a resolver.
- `symbol\_map`: Mapa simbolo -> modulo destino.

**Retorna:** El atributo resuelto desde el modulo destino.

**Lanza:**

- `AttributeError`: Si el simbolo no esta registrado o no existe.
