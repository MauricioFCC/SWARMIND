<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.routing_mutation_evaluate`

routing\_mutation\_evaluate.py — Fitness compuesto y archivo de variantes.

### `evaluate\_and\_archive(genome: RoutingGenome, archive: QDArchive, \*, quality: float, cost: float, latency: float, context: EvaluationContext) -> ArchiveDecision`

Evalua la variante y la archiva si es sana, nueva o mejora el baseline.

**Retorna:** ArchiveDecision (aceptada o motivo de descarte).
