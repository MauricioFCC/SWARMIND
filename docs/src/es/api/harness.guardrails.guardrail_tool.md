<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.guardrails.guardrail_tool`

guardrail\_tool — Validacion de herramientas (Tool Guardrails) y

### `check\_tool(self: Any, tool\_name: str, args: dict[str, Any] \| None = None) -> GuardrailResult`

Valida una llamada a herramienta contra Tool Guardrails (Capa 4).

### `check\_policy(self: Any, code: str) -> GuardrailResult`

Evalua codigo/politicas contra Policy Guardrails (Capa 5).
