<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.compaction`

Compaction — Structured Compaction para Token Economics (ADR-0018).

### `structured\_compact(text: str, budget\_ratio: float = 0.6, min\_chars: int = 50) -> str`

Comprime texto estructurado preservando secciones criticas.

**Parámetros:**

- `text`: Texto a compactar.
- `budget\_ratio`: Fraccion del texto original a mantener (0.0-1.0).
- `min\_chars`: Minimo de caracteres a mantener siempre.

**Retorna:** Texto compactado.
