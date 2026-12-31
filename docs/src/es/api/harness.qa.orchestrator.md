<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.qa.orchestrator`

L5 — QAOrchestrator: Orquestacion de calidad extremo a extremo.

## `PipelineStatus(Enum)`

Estado final del pipeline orquestado.

## `LayerResult`

Resultado encapsulado de una capa del pipeline.

## `OrchestrationReport`

Reporte consolidado final del pipeline QA 5-capas.

## `QAOrchestrator`

Orquestador del pipeline QA 5-capas.

### `execute(componente: str, test\_files: list[str] \| None = None, especificacion: str \| None = None, resultados\_previos: dict[str, float] \| None = None, config: dict[str, Any] \| None = None) -> OrchestrationReport`

Ejecuta el pipeline completo de calidad 5-capas.
