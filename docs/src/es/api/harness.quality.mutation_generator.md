<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.mutation_generator`

Generador determinista de mutantes AST para la poblacion long-standing.

## `GeneratedMutant`

Mutante generado en memoria (metadatos + fuente mutada).

### `metadata() -> dict[str, object]`

Devuelve los metadatos persistibles del mutante (sin ``source``).

### `generate\_mutants(source: str, rel\_file: str, package: str) -> list[GeneratedMutant]`

Genera todos los mutantes AST de un modulo de forma determinista.
