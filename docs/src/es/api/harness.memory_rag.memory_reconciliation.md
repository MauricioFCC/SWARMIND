<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.memory_reconciliation`

Reconciliacion periodica de memoria (SSGM, Lam et al. 2026).

## `ReconciliationReport`

Resultado de una pasada de reconciliacion.

## `ReconciliationState`

Contador de inserciones para disparar la reconciliacion cada N pasos.

### `should\_run() -> bool`

Indica si toca reconciliar en este paso.

### `reconcile\_collection(store: Any, collection: str, now: dt.datetime \| None = None) -> ReconciliationReport`

Reconcilia una coleccion (injection, tamper y duplicados).
