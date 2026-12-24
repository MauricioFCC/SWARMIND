<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.mining_loop`

Loop de mineria de alpha (spec frontera 11.16 — NVIDIA + AlphaMCTS + QuantaAlpha).

## `MiningLoop`

Loop cerrado de mineria con gates, MCTS y evolucion de trayectorias.

### `diversified\_init(round\_index: int) -> tuple[str, ...]`

Inicializacion diversificada de hipotesis (QuantaAlpha DPI).

### `run\_round(round\_index: int, hypotheses: Sequence[str] \| None = None) -> RoundReport`

Ejecuta una ronda: hipotesis -> AST -> gates -> eval -> zoo.

### `search\_mcts(seed: Expr, iterations: int) -> MCTSResult`

Busqueda MCTS-UCT sobre formulas guiada por backtest (AlphaMCTS).

### `evolve\_pool(pool: Sequence[Trajectory], reflect\_hook: ReflectHook) -> tuple[Trajectory, ...]`

Evoluciona un pool: crossover por pares + mutacion del peor.
