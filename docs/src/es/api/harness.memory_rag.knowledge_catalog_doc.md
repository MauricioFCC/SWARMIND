<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.knowledge_catalog_doc`

Render determinista de KNOWLEDGE\_CATALOG.md desde stats vivos.

### `render\_catalog\_markdown(stats: Mapping[str, Any], usage: Mapping[str, Any]) -> str`

Genera KNOWLEDGE\_CATALOG.md con conteos vivos de stats y uso.

**Parámetros:**

- `stats`: Salida de ``KnowledgeCatalog.stats()``.
- `usage`: Salida de ``KnowledgeCatalog.usage\_stats()``.

**Retorna:** Markdown determinista terminado en salto de linea.
