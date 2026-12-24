<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.semantic`

semantic\_layer — Capa semántica gobernada entre agentes IA y datos.

## `SemanticMetric`

Métrica gobernada con definición única y consistente.

## `SemanticDimension`

Dimensión gobernada para filtrado y agregación.

## `SemanticDefinition`

Definición de negocio gobernada.

## `SemanticRoute`

Ruta que mapea un patrón de consulta a un agregado preconstruido.

## `SemanticLayer`

Capa semántica gobernada entre IA y almacén de datos.

### `route\_query(query: str) -> SemanticRoute \| None`

Encuentra la primera ruta cuyo patrón matchea la consulta.

### `cost\_reduction\_for(target\_aggregate: str) -> float \| None`

Devuelve el ratio de reducción de costo de un agregado.

### `estimate\_routed\_cost(direct\_cost: float, route: SemanticRoute) -> float`

Estima el costo de cómputo usando la ruta en lugar del escaneo.

### `build\_bank\_reference\_layer() -> SemanticLayer`

Construye la capa semántica de referencia del caso bancario.
