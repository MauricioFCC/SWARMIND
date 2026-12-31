<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.iso_budget`

iso\_budget.py — comparación de brazos con presupuesto idéntico (SP-03).

## `Budget`

Límite de recursos por brazo.

## `BudgetSpend`

Consumo acumulado de un brazo.

## `BudgetExceeded(RuntimeError)`

Se intentó consumir por encima del presupuesto asignado.

### `fits(budget: Budget, spend: BudgetSpend) -> bool`

Indica si el consumo cabe en el presupuesto.

**Parámetros:**

- `budget`: Límite.
- `spend`: Consumo.

**Retorna:** True si todos los ejes están dentro del límite.

### `remaining(budget: Budget, spend: BudgetSpend) -> Budget`

Presupuesto restante (acotado a cero).

**Parámetros:**

- `budget`: Límite.
- `spend`: Consumo.

**Retorna:** Nuevo ``Budget`` con lo que queda.

### `allocate\_iso(names: Sequence[str], budget: Budget) -> dict[str, Budget]`

Asigna el mismo presupuesto a cada brazo.

**Parámetros:**

- `names`: Nombres de brazos (no vacío).
- `budget`: Presupuesto común.

**Retorna:** Dict nombre -> presupuesto idéntico.

**Lanza:**

- `ValueError`: Si ``names`` está vacío.

## `BudgetMeter`

Contador de consumo que nunca permite sobrepasar el presupuesto.

### `remaining() -> Budget`

Presupuesto restante.

**Retorna:** ``Budget`` restante.

### `charge(\*, tokens: int = 0, tool\_calls: int = 0, cost\_usd: float = 0.0) -> BudgetSpend`

Carga consumo y falla si excede el presupuesto.

**Parámetros:**

- `tokens`: Tokens a cargar (>=0).
- `tool\_calls`: Tool calls a cargar (>=0).
- `cost\_usd`: Coste a cargar (>=0).

**Retorna:** Consumo acumulado tras el cargo.

**Lanza:**

- `ValueError`: Si algún cargo es negativo.
- `BudgetExceeded`: Si el consumo excedería el límite.

## `ArmRun`

Resultado de un brazo con su consumo.

## `IsoBudgetComparison`

Comparación válida solo si ambos brazos respetaron el presupuesto.

### `compare\_iso(budget: Budget, baseline: ArmRun, candidate: ArmRun) -> IsoBudgetComparison`

Compara dos brazos exigiendo presupuesto idéntico y respetado.

**Parámetros:**

- `budget`: Presupuesto común a ambos brazos.
- `baseline`: Brazo base.
- `candidate`: Brazo candidato.

**Retorna:** ``IsoBudgetComparison``; si algún brazo se excedió, ``valid=False``.
