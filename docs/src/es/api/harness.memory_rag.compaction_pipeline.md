<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.compaction_pipeline`

compaction\_pipeline.py — Compactacion en 2 fases: prune luego summarize (ADR-0077).

### `prune\_then\_summarize(session\_text: str, budget\_ratio: float = 0.6, store: ArtifactStore \| None = None) -> str`

Evicta tool-results grandes a artifacts y compacta el resto.

**Parámetros:**

- `session\_text`: Texto completo de la sesion (puede ser vacio).
- `budget\_ratio`: Fraccion a mantener en la fase 2.
- `store`: ArtifactStore inyectable (default: uno nuevo en memoria).

**Retorna:** Texto compactado con previews+handles en lugar de outputs crudos.
