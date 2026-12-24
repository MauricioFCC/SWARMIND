<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.minority_sentinel`

minority\_sentinel.py — Sentinel de minoria / mayoria revertible (ACL 2026).

## `SentinelVerdict`

Veredicto del sentinel sobre una agregacion por mayoria.

## `MinoritySentinel`

Meta-clasificador que revierte la mayoria hacia la minoria mas fuerte.

### `agreement(answers: list[str]) -> float`

Fraccion de apoyo del grupo mayoritario (mayoria exacta).

**Parámetros:**

- `answers`: Respuestas individuales. Vacio -> 0.0.

**Retorna:** Fraccion en [0, 1] del grupo mayoritario.

### `review(majority\_answer: str, all\_answers: list[str], \*, override\_signal: bool \| None = None) -> SentinelVerdict`

Revisa la mayoria y decide si revertirla hacia la minoria.

**Retorna:** SentinelVerdict con reversion, minoria, razon y confianza.

**Lanza:**

- `ValueError`: Si los votos son invalidos (WHAT+WHY+WHERE).
