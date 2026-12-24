<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.routing_mutation_descriptor`

routing\_mutation\_descriptor.py — Distancia semantica y descriptor de nicho.

### `genome\_distance(left: RoutingGenome, right: RoutingGenome) -> float`

Distancia semantica ponderada entre dos genomas (0.0 = identicos).

### `cost\_bucket\_for(budget\_tokens: int) -> str`

Discretiza el presupuesto de tokens en un bucket de coste.

### `depth\_bucket\_for(topology: str) -> str`

Deriva el bucket de profundidad a partir de la topologia.

### `behavior\_descriptor(genome: RoutingGenome, \*, cost\_bucket: str, depth\_bucket: str) -> str`

Construye la clave de nicho con 4 ejes discretizados y estables.
