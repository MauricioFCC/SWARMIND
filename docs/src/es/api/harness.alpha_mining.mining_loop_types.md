<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.mining_loop_types`

Tipos, hooks y operadores de trayectoria del loop de mineria alpha.

## `Role(str, Enum)`

Roles del bucle cerrado (NVIDIA signal/code/eval).

## `MiningContext`

Bundle de prompt dinamico entregado a las hooks (Hubble dynamic prompt).

## `LoopConfig`

Parametros del loop (SSOT del experimento, patron NVIDIA config.yml).

## `RoundReport`

Resultado de una ronda de mineria.

## `TrajectoryStep`

Segmento de una trayectoria de mineria (QuantaAlpha).

## `Trajectory`

Trayectoria end-to-end de mineria (QuantaAlpha: unidad de evolucion).

## `MCTSResult`

Resultado determinista de ``search\_mcts``.

### `mutate(traj: Trajectory, reflect\_hook: ReflectHook) -> Trajectory`

Mutacion segment-local (QuantaAlpha): reescribe SOLO el paso fallido.

### `crossover(better: Trajectory, worse: Trajectory) -> Trajectory`

Crossover de segmentos (QuantaAlpha): hipotesis del mejor + formula del otro.
