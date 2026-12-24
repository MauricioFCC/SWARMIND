<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.routing_mutation_archive`

routing\_mutation\_archive.py — Archivo Quality-Diversity (MAP-Elites/CVT).

## `QDArchive`

Archivo Quality-Diversity: mejor variante por nicho (MAP-Elites/CVT).

### `add(scored: ScoredGenome) -> bool`

Incorpora una variante si mejora la mejor de su nicho.

### `best\_per\_niche() -> dict[str, ScoredGenome]`

Copia del mejor genoma por nicho.

### `niches() -> tuple[str, ...]`

Descriptores de nicho ocupados, ordenados (determinista).

### `novelty(genome: RoutingGenome) -> float`

Distancia semantica media del genoma al resto del archivo.
