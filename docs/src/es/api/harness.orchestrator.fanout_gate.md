<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.fanout_gate`

fanout\_gate.py — Anti-sobre-descomposicion (ADR-0075).

## `FanoutDecision(enum.Enum)`

Decision del gate (enum inmutable).

### `should\_fanout(baseline\_success: float, force: bool = False) -> FanoutDecision`

Decide si el fan-out multi-agente vale la pena.
