<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.workflow_patterns`

workflow\_patterns.py — Patrones de flujo reutilizables para orquestacion de agentes.

## `PatternResult`

Resultado estandar de cualquier workflow pattern.

### `evaluator\_optimizer(generator\_fn: AgentFn, evaluator\_fn: EvaluatorFn, task: str, max\_iterations: int = 3, quality\_threshold: float = 0.8, task\_id: str = '') -> PatternResult`

Genera → Evalua → Loop hasta threshold o max\_iterations.

### `voting(generator\_fns: list[AgentFn], evaluator\_fn: EvaluatorFn, task: str, task\_id: str = '') -> PatternResult`

N agentes generan variantes → Se rankean → Mejor se entrega.

### `critique\_revise(generator\_fn: AgentFn, critic\_fn: CriticFn, task: str, max\_iterations: int = 3, task\_id: str = '') -> PatternResult`

Genera → Critica → Revisa → Loop hasta sin critica o max\_iterations.

### `parallel\_transform(transform\_fns: list[AgentFn], merge\_fn: MergeFn, task: str, task\_id: str = '') -> PatternResult`

Fan-out a N transformadores → Cada uno transforma → Fan-in merge.

### `run\_with\_timeout(fn: Callable, timeout\_sec: float = 30.0, \*args, \*\*kwargs) -> Any`

Ejecuta una funcion con timeout.
