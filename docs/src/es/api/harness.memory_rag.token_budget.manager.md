<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.token_budget.manager`

Budget manager a nivel de sesion: ``BudgetManager`` y singleton.

### `get\_token\_budget\_manager() -> Any`

Retorna el TokenBudgetManager global (singleton perezoso).

**Retorna:** Instancia unica de ``TokenBudgetManager``.

## `BudgetManager`

Manages token budgets across all agents in a session.

### `register\_agent(agent\_id: str, budget: int \| None = None, priority: int = PRIORITY\_NORMAL, session\_id: str \| None = None) -> TokenBudget`

Registra un agente con su presupuesto de tokens.

**Parámetros:**

- `agent\_id`: Identificador del agente.
- `budget`: Presupuesto explicito opcional.
- `priority`: Prioridad del agente.
- `session\_id`: Sesion padre opcional.

### `get\_budget(agent\_id: str) -> TokenBudget \| None`

Get an agent's budget.

### `get\_or\_create(agent\_id: str, budget: int \| None = None, priority: int = PRIORITY\_NORMAL) -> TokenBudget`

Get existing budget or create one.

### `redistribute\_idle() -> dict[str, int]`

Redistribuye presupuesto ocioso de agentes inactivos a activos.

**Retorna:** Dict {agent\_id: tokens\_received}.

### `session\_snapshot(session\_id: str) -> dict[str, Any]`

Get budget snapshot for all agents in a session.

### `reset\_session(session\_id: str) -> int`

Reset all budgets for a session. Returns count of agents reset.

### `get\_stats() -> dict[str, Any]`

Get global budget manager statistics.
