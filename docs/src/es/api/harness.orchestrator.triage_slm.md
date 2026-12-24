<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.triage_slm`

triage\_slm.py — Triage con SLM + cascada determinista a DifficultyRouter.

## `TriageResult`

Resultado del triage.

## `TriageSLM`

Triage con small model inyectado y fallback determinista.

### `triage(text: str) -> TriageResult`

Clasifica ``text`` con el SLM y cae al fallback ante cualquier fallo.

**Parámetros:**

- `text`: Tarea del usuario.

**Retorna:** ``TriageResult`` siempre valido (nunca lanza; ante fallo usa

**Retorna:** meth:`fallback`).

### `fallback(text: str) -> TriageResult`

Clasifica con ``DifficultyRouter`` (cascada determinista, no lanza).

**Parámetros:**

- `text`: Tarea del usuario (puede ser vacia).

**Retorna:** ``TriageResult`` traducido desde ``ComplexityLevel`` a 1..5; si el

**Retorna:** router falla, una complejidad de reserva valida.
