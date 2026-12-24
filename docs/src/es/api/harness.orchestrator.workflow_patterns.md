<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflow_patterns`

workflow\_patterns.py — Patrones de flujo reutilizables para orquestacion de agentes.

## `PatternResult`

Resultado estandar de cualquier workflow pattern.

### `evaluator\_optimizer(generator\_fn: AgentFn, evaluator\_fn: EvaluatorFn, task: str, max\_iterations: int = 3, quality\_threshold: float = 0.8, task\_id: str = '') -> PatternResult`

Genera → Evalua → Loop hasta threshold o max\_iterations.

**Parámetros:**

- `generator\_fn`: Funcion que genera una solucion.
- `evaluator\_fn`: Funcion que evalua calidad (0..1).
- `task`: Descripcion de la tarea.
- `max\_iterations`: Maximo de iteraciones.
- `quality\_threshold`: Umbral de calidad para aceptar.
- `task\_id`: ID opcional para trazabilidad.

**Retorna:** PatternResult con la mejor solucion encontrada.

### `voting(generator\_fns: list[AgentFn], evaluator\_fn: EvaluatorFn, task: str, task\_id: str = '') -> PatternResult`

N agentes generan variantes → Se rankean → Mejor se entrega.

**Parámetros:**

- `generator\_fns`: Lista de funciones generadoras (3-5 ideal).
- `evaluator\_fn`: Funcion que evalua calidad (0..1).
- `task`: Descripcion de la tarea.
- `task\_id`: ID opcional para trazabilidad.

**Retorna:** PatternResult con la mejor variante.

### `critique\_revise(generator\_fn: AgentFn, critic\_fn: CriticFn, task: str, max\_iterations: int = 3, task\_id: str = '') -> PatternResult`

Genera → Critica → Revisa → Loop hasta sin critica o max\_iterations.

**Parámetros:**

- `generator\_fn`: Funcion que genera/refina una solucion.
- `critic\_fn`: Funcion que devuelve critica ("" = sin objeciones).
- `task`: Descripcion de la tarea.
- `max\_iterations`: Maximo de iteraciones.
- `task\_id`: ID opcional para trazabilidad.

**Retorna:** PatternResult con la solucion revisada.

### `parallel\_transform(transform\_fns: list[AgentFn], merge\_fn: MergeFn, task: str, task\_id: str = '') -> PatternResult`

Fan-out a N transformadores → Cada uno transforma → Fan-in merge.

**Parámetros:**

- `transform\_fns`: Lista de funciones transformadoras (ejecutadas en paralelo).
- `merge\_fn`: Funcion que mergea todos los resultados.
- `task`: Descripcion de la tarea.
- `task\_id`: ID opcional para trazabilidad.

**Retorna:** PatternResult con el resultado mergeado.

### `run\_with\_timeout(fn: Callable, timeout\_sec: float = 30.0, \*args, \*\*kwargs) -> Any`

Ejecuta una funcion con timeout.
