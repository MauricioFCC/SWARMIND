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

**Parámetros:**

- `query`: Consulta en lenguaje natural.

**Retorna:** La ruta correspondiente, o None si ninguna matchea.

### `cost\_reduction\_for(target\_aggregate: str) -> float \| None`

Devuelve el ratio de reducción de costo de un agregado.

**Parámetros:**

- `target\_aggregate`: Nombre del agregado destino.

**Retorna:** El ratio (costo\_enrutado / costo\_directo), o None si el

**Retorna:** agregado no tiene ruta asociada.

### `estimate\_routed\_cost(direct\_cost: float, route: SemanticRoute) -> float`

Estima el costo de cómputo usando la ruta en lugar del escaneo.

**Parámetros:**

- `direct\_cost`: Costo del escaneo directo (mismas unidades).
- `route`: Ruta por la que se enruta la consulta.

**Retorna:** Costo estimado tras aplicar el ratio de la ruta.

### `build\_bank\_reference\_layer() -> SemanticLayer`

Construye la capa semántica de referencia del caso bancario.

**Retorna:** Una nueva instancia inmutable lista para usar en tests o demos.
