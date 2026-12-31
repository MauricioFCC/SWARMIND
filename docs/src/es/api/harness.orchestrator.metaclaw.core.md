<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.metaclaw.core`

MetaClaw — núcleo del meta-aprendiz (extraccion mecanica).

## `MetaClaw(\_SelectionMixin)`

Selector adaptativo de herramientas con meta-aprendizaje.

### `record\_outcome(task\_type: str, context: dict[str, Any], tool\_name: str, success: bool, latency: float, cost: float, confidence: float = 0.0) -> SelectionRecord`

Registra el resultado de una ejecucion y actualiza el modelo.
