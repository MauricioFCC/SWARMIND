<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.complex_problems.budget`

Escalera de presupuesto de ataque (ciclo 11.17 — AlphaProof Nexus).

## `BudgetLadder`

Escalera monotonamente creciente de presupuestos por intento.

### `allocate(attempt: int) -> int`

Presupuesto del intento ``attempt`` (capado en el ultimo rung).

## `AttackBudget`

Gasto acumulado: grants por intento + tope global de episodios.

### `start\_attempt(attempt: int) -> int`

Reserva el presupuesto del intento y devuelve los episodios otorgados.

### `consume(cost: int) -> None`

Gasta ``cost`` episodios del grant actual.

**Lanza:**

- `ValueError`: Si el costo es negativo o excede el grant restante.
