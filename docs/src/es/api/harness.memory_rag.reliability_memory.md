<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.reliability_memory`

Memoria de confiabilidad online (Sigma-Mem, ADR-0039 #6, arXiv 2607.27958).

## `ReliabilityMemory`

Memoria de confiabilidad online por agente con persistencia JSON atomica.

### `record\_outcome(agent: str, task\_type: str, success: bool, meta: dict[str, Any] \| None = None) -> None`

Registra una evidencia de competencia (exito o fallo) para un agente.

**Parámetros:**

- `agent`: Identificador del agente.
- `task\_type`: Tipo de tarea evaluado.
- `success`: True si el outcome fue exitoso.
- `meta`: Metadatos opcionales (JSON-serializable).

**Lanza:**

- `ValueError`: Si ``agent`` o ``task\_type`` son vacios/no string.
- `TypeError`: Si ``success`` no es bool.

### `get\_reliability(agent: str, task\_type: str \| None = None) -> float`

Retorna el success-rate con suavizado Laplace para un agente.

**Parámetros:**

- `agent`: Identificador del agente.
- `task\_type`: Si se provee, la confiabilidad se calcula solo para ese
tipo de tarea; si no, se agrega sobre todos los tipos.

**Retorna:** float en [0, 1]: (successes + 1) / (total + 2). Agente sin evidencia

**Retorna:** retorna 0.5 (cold-start neutro).

**Lanza:**

- `ValueError`: Si ``agent`` es vacio o no string.

### `get\_ranked\_agents(task\_type: str \| None = None) -> list[tuple[str, float]]`

Ranking de agentes por confiabilidad, ordenado descendente.

**Parámetros:**

- `task\_type`: Si se provee, el ranking usa solo la evidencia de ese
tipo de tarea; si no, la agregada sobre todos los tipos.

**Retorna:** list[(agent, score)] con score Laplace en [0, 1]; agentes sin

**Retorna:** evidencia para el filtro puntuan 0.5. Desempates por nombre

**Retorna:** (orden estable y determinista).

### `get\_stats() -> dict[str, Any]`

Resumen estadistico de la memoria de confiabilidad.

**Retorna:** dict con version, agentes, eventos, desglose por agente/tarea y path.

### `clear() -> None`

Limpia toda la evidencia registrada y persiste el estado vacio.
