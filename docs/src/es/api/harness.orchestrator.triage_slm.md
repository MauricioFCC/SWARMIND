<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.triage_slm`

triage\_slm.py — Triage con SLM + cascada determinista a DifficultyRouter.

## `TriageResult`

Resultado del triage.

## `TriageSLM`

Triage con small model inyectado y fallback determinista.

### `triage(text: str) -> TriageResult`

Clasifica ``text`` con el SLM y cae al fallback ante cualquier fallo.

### `fallback(text: str) -> TriageResult`

Clasifica con ``DifficultyRouter`` (cascada determinista, no lanza).
