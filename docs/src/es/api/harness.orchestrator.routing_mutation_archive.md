<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.routing_mutation_archive`

routing\_mutation\_archive.py — Archivo Quality-Diversity (MAP-Elites/CVT).

## `QDArchive`

Archivo Quality-Diversity: mejor variante por nicho (MAP-Elites/CVT).

### `add(scored: ScoredGenome) -> bool`

Incorpora una variante si mejora la mejor de su nicho.

**Parámetros:**

- `scored`: Variante puntuada con su descriptor.

**Retorna:** True si se archivo (nicho nuevo o mejora); False si se descarto.

### `best\_per\_niche() -> dict[str, ScoredGenome]`

Copia del mejor genoma por nicho.

**Retorna:** Mapa descriptor -> ScoredGenome (copia defensiva).

### `niches() -> tuple[str, ...]`

Descriptores de nicho ocupados, ordenados (determinista).

**Retorna:** Tupla ordenada de claves de nicho.

### `novelty(genome: RoutingGenome) -> float`

Distancia semantica media del genoma al resto del archivo.

**Parámetros:**

- `genome`: Genoma consultado.

**Retorna:** Media de distancias en [0, 1]; 0.0 si el archivo esta vacio.
