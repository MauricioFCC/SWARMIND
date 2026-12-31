<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflows.test_dependency_map`

test\_dependency\_map.py - Mapa de dependencias src<->tests (TDAD, arXiv 2603.17973).

## `DependencyEntry`

Entrada del mapa: un archivo src y los tests que lo cubren.

### `summary() -> str`

Genera un resumen legible de la entrada para inyectar al agente.

**Retorna:** Cadena con la ruta src, los tests que la cubren y los simbolos

**Retorna:** importados (p.ej. "src/agent\_bus.py cubierto por test\_agent\_bus.py").

## `TestDependencyMap`

Mapa de dependencias src<->tests via AST para inyectar contexto.

### `build() -> tuple[DependencyEntry, ...]`

Analiza src y tests y genera las entradas con cobertura real.

### `tests\_for(src\_path: str) -> tuple[str, ...]`

Devuelve los tests que cubren un src dado (para inyectar al agente).

**Parámetros:**

- `src\_path`: Ruta del archivo fuente consultado.

**Retorna:** Tupla de rutas de tests que cubren el src, o vacio si ninguno.

**Lanza:**

- `FileNotFoundError`: Si el archivo fuente no existe.

### `render() -> str`

Renderiza el mapa como texto markdown para el skill del agente.

**Retorna:** Tabla markdown "\| src \| tests \|" con una fila por entrada en la

**Retorna:** forma "cambias X -> corre: test\_a.py, test\_b.py".

### `coverage\_stats() -> dict[str, int]`

Metricas de cobertura del mapa de dependencias.

**Retorna:** Dict con total\_src, src\_with\_tests, src\_without\_tests y total\_tests.
