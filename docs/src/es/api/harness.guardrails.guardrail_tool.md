<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.guardrails.guardrail_tool`

guardrail\_tool — Validacion de herramientas (Tool Guardrails) y

### `check\_tool(self: Any, tool\_name: str, args: dict[str, Any] \| None = None) -> GuardrailResult`

Valida una llamada a herramienta contra Tool Guardrails (Capa 4).

**Parámetros:**

- `self`: Instancia de GuardrailEngine.
- `tool\_name`: Nombre de la herramienta a validar.
- `args`: Argumentos de la llamada (para validacion contextual).

**Retorna:** GuardrailResult con:
- BLOCK si la tool no esta permitida.
- PASS si la tool es segura y permitida.

### `check\_policy(self: Any, code: str) -> GuardrailResult`

Evalua codigo/politicas contra Policy Guardrails (Capa 5).

**Parámetros:**

- `self`: Instancia de GuardrailEngine.
- `code`: Codigo fuente a evaluar contra politicas de governance.

**Retorna:** GuardrailResult con:
- FLAG si hay violaciones de governance.
- PASS si cumple todas las politicas.
