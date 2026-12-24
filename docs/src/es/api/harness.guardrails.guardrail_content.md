<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.guardrails.guardrail_content`

guardrail\_content — Validacion de contenido (Content Guardrails, Capa 3).

### `check\_content(self: Any, text: str) -> GuardrailResult`

Evalua contenido arbitrario contra Content Guardrails (Capa 3).

**Parámetros:**

- `self`: Instancia de GuardrailEngine.
- `text`: Texto del contenido a evaluar.

**Retorna:** GuardrailResult con el resultado acumulado de las reglas CONTENT.
