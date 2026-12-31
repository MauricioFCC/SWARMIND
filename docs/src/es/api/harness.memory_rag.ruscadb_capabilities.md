<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_capabilities`

Informe de capacidades de RuscaDB: qué expone la DLL y qué usa Swarmind.

## `FeatureStatus`

Estado de una feature respecto de la DLL cargada.

## `CapabilityReport`

Informe completo de capacidades de la DLL y su aprovechamiento.

### `as\_dict() -> dict[str, object]`

Vista serializable (para CLI/JSON).

### `probe(dll: dict[str, bool] \| None = None) -> CapabilityReport`

Construye el informe de capacidades.

**Parámetros:**

- `dll`: Mapa símbolo->disponible (DI/tests); ``None`` consulta la DLL real.

**Retorna:** ``CapabilityReport`` con features y faltantes.

### `recommendations(report: CapabilityReport) -> list[str]`

Recomendaciones legibles según los símbolos faltantes.
