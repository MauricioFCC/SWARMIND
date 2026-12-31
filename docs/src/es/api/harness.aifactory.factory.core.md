<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.aifactory.factory.core`

AIFactory core — clase base ``AIFactory``.

## `AIFactory(\_PipelineMixin, \_LayerExecutorMixin)`

Orquestador del pipeline AI Factory de 7 capas.

### `get\_status() -> FactoryStatus`

Retorna el estado actual del pipeline.

**Retorna:** FactoryStatus actual del orquestador.

### `get\_metrics() -> dict[str, Any]`

Retorna las metricas acumuladas de todas las ejecuciones.

**Retorna:** Diccionario con metricas del factory.

### `reset() -> None`

Reinicia el estado del factory a valores iniciales.
