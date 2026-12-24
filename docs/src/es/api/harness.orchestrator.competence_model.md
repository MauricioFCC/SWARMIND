<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.competence_model`

competence\_model.py — Beta posterior por (agente, skill) + Thompson (ADR-0075).

## `BetaPosterior`

Posterior Beta de un par (agente, skill).

### `evidence\_weight(smoothing: float = EVIDENCE\_SMOOTHING\_K) -> float`

Peso de confianza por evidencia acumulada: n/(n+k).

**Parámetros:**

- `smoothing`: Constante k de suavizado (mayor = mas conservador).

**Retorna:** n / (n + smoothing), o 0.0 si no hay observaciones reales.

## `CompetenceModel`

Competencia (agente x skill) con Beta posteriors y Thompson sampling.

### `update(agent: str, skill: str, success: bool) -> None`

Actualiza la posterior con un execution trace.

**Parámetros:**

- `agent`: Agente que ejecuto.
- `skill`: Skill ejecutada.
- `success`: True si la ejecucion fue exitosa.

**Lanza:**

- `ValueError`: Si el par es desconocido.

### `posterior(agent: str, skill: str) -> BetaPosterior`

Posterior actual del par (agente, skill).

**Parámetros:**

- `agent`: Agente.
- `skill`: Skill.

**Retorna:** BetaPosterior frozen.

**Lanza:**

- `ValueError`: Si el par es desconocido.

### `select(skill: str, cost\_weight: float = 0.0, costs: dict[str, float] \| None = None) -> str`

Selecciona agente con Thompson sampling (o utilidad costo-ajustada).

**Parámetros:**

- `skill`: Skill a ejecutar.
- `cost\_weight`: Lambda de penalizacion de costo (0 = solo competencia).
- `costs`: Costo por agente (ej. tokens estimados o USD).

**Retorna:** Agente seleccionado.

**Lanza:**

- `ValueError`: Si la skill es desconocida.

### `imp\_at\_k(metric\_fn, k: int) -> float`

Mejora transferente por experimento (HyperAgents imp@k).

**Parámetros:**

- `metric\_fn`: Callable(model) -> metrica a comparar entre snapshots.
- `k`: Numero de experimentos entre el primer y el ultimo snapshot.

**Retorna:** (metrica\_ultima - metrica\_primera\_snapshot) / max(k, 1); 0.0 si

**Retorna:** hay menos de 2 snapshots.

**Lanza:**

- `ValueError`: Si k < 1 (WHAT+WHY+WHERE).
