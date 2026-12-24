<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.trace_viewer`

trace\_viewer.py — Export + replay determinista de trazas (ADR-0079, OMA).

### `export\_trace(decisions: list[dict], path: Path) -> Path`

Exporta decisiones a trace.jsonl (1 JSON por linea).

**Parámetros:**

- `decisions`: Lista de dicts serializables (agent/action/task\_id...).
- `path`: Destino (se crea su directorio padre si falta).

**Retorna:** La misma ruta (para encadenar con replay).

### `replay\_trace(path: Path, player: Callable[[dict], str]) -> list[str]`

Re-ejecuta una traza con el player inyectado (determinista, sin LLM).

**Parámetros:**

- `path`: trace.jsonl a re-ejecutar.
- `player`: Callable (decision) -> resultado (puro, sin modelo).

**Retorna:** Resultados en el mismo orden de la traza.

**Lanza:**

- `FileNotFoundError`: Si la traza no existe (WHAT+WHY+WHERE).
- `ValueError`: Si una linea no es JSON valido.
