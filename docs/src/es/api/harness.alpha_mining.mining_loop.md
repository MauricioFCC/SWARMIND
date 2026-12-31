<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.mining_loop`

Loop de mineria de alpha (spec frontera 11.16 — NVIDIA + AlphaMCTS + QuantaAlpha).

## `MiningLoop`

Loop cerrado de mineria con gates, MCTS y evolucion de trayectorias.

### `diversified\_init(round\_index: int) -> tuple[str, ...]`

Inicializacion diversificada de hipotesis (QuantaAlpha DPI).

**Parámetros:**

- `round\_index`: Ronda de mineria.

**Retorna:** ``pool\_size`` hipotesis de variantes distintas (sin repeticion).

### `run\_round(round\_index: int, hypotheses: Sequence[str] \| None = None) -> RoundReport`

Ejecuta una ronda: hipotesis -> AST -> gates -> eval -> zoo.

**Parámetros:**

- `round\_index`: Ronda de mineria.
- `hypotheses`: Hipotesis explicitas; si se omiten usa DPI.

**Retorna:** Reporte con aceptadas y rechazadas (formula, razon).

### `search\_mcts(seed: Expr, iterations: int) -> MCTSResult`

Busqueda MCTS-UCT sobre formulas guiada por backtest (AlphaMCTS).

**Parámetros:**

- `seed`: Formula inicial.
- `iterations`: Expansiones a realizar.

**Retorna:** Mejor formula, score, visitas y aceptadas de la busqueda.

### `evolve\_pool(pool: Sequence[Trajectory], reflect\_hook: ReflectHook) -> tuple[Trajectory, ...]`

Evoluciona un pool: crossover por pares + mutacion del peor.

**Parámetros:**

- `pool`: Trayectorias actuales (no vacias para mutar).
- `reflect\_hook`: Reflexion para la mutacion segment-local.

**Retorna:** Pool de descendientes: ``len(pool)//2`` crossovers (pares por

**Retorna:** recompensa) + 1 mutacion del peor.
