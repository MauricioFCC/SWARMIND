<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.guardrails.pipeline_guard`

pipeline\_guard — Guardrail EN LINEA para pipelines de agentes.

## `GuardScreen`

Resultado inmutable del screening de un texto contra los guardrails.

### `blocked\_reason() -> str \| None`

Razon del bloqueo (None si ``passed``).

**Retorna:** Violaciones unidas en un string, o None si el texto paso.

## `PipelineGuard`

Guardrail en linea que screen-ea outputs de agentes con el engine real.

### `screen(text: str, layer: str = 'output') -> GuardScreen`

Evalua ``text`` en la capa dada y devuelve el veredicto.

**Parámetros:**

- `text`: Texto a evaluar.
- `layer`: Capa del engine: "input" \| "output" \| "content".

**Retorna:** GuardScreen con el veredicto; ``passed`` False solo si BLOCK.

**Lanza:**

- `TypeError`: Si ``text`` no es str.
- `ValueError`: Si ``layer`` no es valida.
