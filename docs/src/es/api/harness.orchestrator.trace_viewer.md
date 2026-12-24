<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.trace_viewer`

trace\_viewer.py — Export + replay determinista de trazas (ADR-0079, OMA).

### `export\_trace(decisions: list[dict], path: Path) -> Path`

Exporta decisiones a trace.jsonl (1 JSON por linea).

### `replay\_trace(path: Path, player: Callable[[dict], str]) -> list[str]`

Re-ejecuta una traza con el player inyectado (determinista, sin LLM).
