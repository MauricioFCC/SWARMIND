<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.content_restrictor`

content\_restrictor.py — Restrictor markdown organico (ADR-0088, SerpApi).

### `restrict\_markdown(raw: str) -> str`

Restringe contenido a markdown organico ( SerpApi-style).

**Parámetros:**

- `raw`: JSON de buscador o markdown (no vacio).

**Retorna:** Markdown solo-organico (o el texto limpio si no era JSON).

**Lanza:**

- `ValueError`: Si el input esta vacio (WHAT+WHY+WHERE).
