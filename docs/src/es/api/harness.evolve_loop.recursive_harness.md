<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.recursive_harness`

Recursive harnessing integration (Harness2-inspired) for SWARMIND evolve loop.

## `RecursiveHarness`

Wraps Harness2 recursive harnessing for SWARMIND self-improvement.

### `run(task\_id: str, base\_harness: HarnessTree, executor: Callable[[str, Any], Any], \*, mode: str = 'parallel', k: int = 1, job: str = 'improve harness') -> ModeResult`

_Sin docstring._

### `run\_bounded(task\_id: str, base\_harness: HarnessTree, executor: Callable[[str, Any], Any], \*, score\_fn: Callable[[int, Any], float] \| None = None, max\_depth: int \| None = None, max\_tokens: int \| None = None, timeout\_sec: float \| None = None) -> dict[str, Any]`

Ejecuta la recursion con limites de recursos (Spec recursive-harness).

**Parámetros:**

- `task\_id`: Identificador de la tarea.
- `base\_harness`: Harness base.
- `executor`: Ejecutor de probes.
- `score\_fn`: Funcion de score (depth, state) -> float.
- `max\_depth`: Profundidad maxima.
- `max\_tokens`: Tokens maximos.
- `timeout\_sec`: Timeout en segundos.

**Retorna:** Resultado de BoundedRecursion.run().

### `adopt(harness\_id: str, tree: HarnessTree, \*, lesson: str = '') -> None`

_Sin docstring._

### `guidance() -> str`

_Sin docstring._
