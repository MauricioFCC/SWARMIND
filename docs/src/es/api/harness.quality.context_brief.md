<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.context_brief`

context\_brief.py — Paquete de contexto acotado para ahorrar tokens.

## `FileStat`

Cambios de un archivo en el diff.

## `Brief`

Contexto acotado de una tarea.

### `to\_dict() -> dict[str, object]`

Serializa el brief.

**Retorna:** Dict con listas (apto para JSON).

### `build\_brief(spec\_md: str, diff: str = '', \*, max\_chars: int = DEFAULT\_MAX\_CHARS) -> Brief`

Construye el contexto acotado.

**Parámetros:**

- `spec\_md`: Spec.
- `diff`: Diff.
- `max\_chars`: Presupuesto (>= MIN\_BUDGET).

### `render\_brief(brief: Brief) -> str`

Renderiza el brief final.

**Parámetros:**

- `brief`: Brief construido.

**Retorna:** Markdown acotado.
