<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.trajectory_compressor`

Trajectory Compressor — conversation compression + SelfCompact.

## `TrajectoryCompressor`

Comprime trayectorias de conversacion multi-turno.

### `compress(conversation: list[dict[str, Any]], target\_tokens: int \| None = None, phase: str \| None = None) -> list[dict[str, Any]]`

Comprime una trayectoria de conversacion.

### `get\_stats() -> dict[str, Any]`

Return compressor statistics.

### `get\_compact\_rubric() -> str`

Retorna un prompt/rubric ligero para que el LLM decida si compactar.

**Retorna:** String con el rubric formateado para incluir en system prompt.

### `mark\_trajectory\_phase(phase: str) -> None`

Marca la fase actual de la trayectoria para decisiones de compactacion.

**Parámetros:**

- `phase`: Fase de la trayectoria.
Valores: exploring, resolving, converging, stuck, completed.

**Lanza:**

- `ValueError`: Si la fase no es valida.

### `should\_compact(phase: str, context\_usage\_pct: float, turn\_count: int) -> bool`

Implementa la logica del rubric Self-Compact.

**Parámetros:**

- `phase`: Fase actual de la trayectoria.
- `context\_usage\_pct`: Porcentaje de contexto usado (0-100).
- `turn\_count`: Numero de turnos en la trayectoria.

**Retorna:** True si se debe compactar, False en caso contrario.

### `compress\_conversation(conversation: list[dict[str, Any]], target\_tokens: int \| None = None, phase: str \| None = None) -> list[dict[str, Any]]`

Comprime una conversacion multi-turno (funcion de conveniencia).

**Parámetros:**

- `conversation`: Lista de mensajes con 'role' y 'content'.
- `target\_tokens`: Target de tokens (default: auto).
- `phase`: Fase de trayectoria para SelfCompact (opcional).

**Retorna:** Lista comprimida.
