<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.test_dependency_map`

test\_dependency\_map.py - Mapa de dependencias src<->tests (TDAD, arXiv 2603.17973).

## `DependencyEntry`

Entrada del mapa: un archivo src y los tests que lo cubren.

### `summary() -> str`

Genera un resumen legible de la entrada para inyectar al agente.

## `TestDependencyMap`

Mapa de dependencias src<->tests via AST para inyectar contexto.

### `build() -> tuple[DependencyEntry, ...]`

Analiza src y tests y genera las entradas con cobertura real.

### `tests\_for(src\_path: str) -> tuple[str, ...]`

Devuelve los tests que cubren un src dado (para inyectar al agente).

### `render() -> str`

Renderiza el mapa como texto markdown para el skill del agente.

### `coverage\_stats() -> dict[str, int]`

Metricas de cobertura del mapa de dependencias.
