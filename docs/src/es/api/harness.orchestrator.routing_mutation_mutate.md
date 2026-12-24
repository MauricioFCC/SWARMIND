<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.routing_mutation_mutate`

routing\_mutation\_mutate.py — Mutacion determinista de 1-2 genes del genoma.

### `mutate(genome: RoutingGenome, \*, neighbors: Mapping[str, Sequence[str]], rng: random.Random) -> RoutingGenome`

Muta 1-2 genes del genoma de forma determinista con ``rng``.

**Retorna:** Genoma mutado (distinto del original).
