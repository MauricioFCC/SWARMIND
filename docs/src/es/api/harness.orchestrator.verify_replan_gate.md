<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.verify_replan_gate`

verify\_replan\_gate.py — Gate Plan-Execute-Verify-Replan (ADR-0079, VMAO ICLR26).

## `GateDecision(enum.Enum)`

Decision del gate (enum inmutable).

## `GateOutcome`

Resultado de evaluar el gate.

## `VerifyReplanGate`

Gate VMAO: STOP si el plan esta suficiente, REPLAN si no.

### `evaluate(completion: float, confidence: float) -> GateOutcome`

Evalua completitud y confianza contra los umbrales VMAO.
