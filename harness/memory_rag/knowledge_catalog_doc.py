"""Render determinista de KNOWLEDGE_CATALOG.md desde stats vivos.

WHAT: genera el documento de la memoria central con conteos reales del
catalogo y su uso, evitando copias manuales que derivan (Goodhart).
WHERE: ``harness/memory_rag/knowledge_catalog_doc.py``; lo consume
``scripts/knowledge_catalog.py doc --write``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

_HEADER = """# KNOWLEDGE_CATALOG - fuente primaria de contexto tecnico

> **Estado:** activo. Documento **generado** por
> `python scripts/knowledge_catalog.py doc --write` desde los stats vivos
> del catalogo; no editar a mano (SSOT: `$MEMORY_ROOT/data/`).

## Donde vive

- Base: `data/ruscadb.db` (coleccion `knowledge_catalog`).
- Indice de dedupe: `data/knowledge_catalog.index.json`.
- Grafo: `data/knowledge_catalog_graph.json`.
- Seed local: `data/knowledge/local_sources.seed.json` (privado).

## Que contiene ahora
"""

_TAIL = """
## Ciclo obligatorio: consultar -> usar -> feedback -> alimentar

```bash
python scripts/knowledge_catalog.py search "<tema>" --top 5
python scripts/knowledge_catalog.py feedback "<tema>" \\
  --ids <catalog_id> --outcome useful|stale|missing --note "..."
python scripts/knowledge_catalog.py gaps
python scripts/knowledge_catalog.py doc --write
```

## Como consultar

```bash
python scripts/knowledge_catalog.py stats
python scripts/knowledge_catalog.py search "graph rag" --kind paper
python scripts/knowledge_catalog.py graph paper:arxiv-2404.16130 --reverse
```

## Como anadir conocimiento

1. Anade la entrada al seed local o a un seed publico del repo.
2. Verifica: `python scripts/knowledge_catalog.py verify <seed> --check-local`.
3. Ingesta: `python scripts/knowledge_catalog.py ingest <seed>`.
4. Cierra el gap con `feedback ... --outcome useful` y ejecuta `doc --write`.

## Reglas

- Fuente verificable (`url`) y procedencia (`source`, `retrieved_at`).
- Sin secretos ni rutas personales.
- Reingesta idempotente: usa `remove` si una entrada obsoleta cambia de URL.
"""


def _counts(mapping: Mapping[str, Any]) -> str:
    """Formatea conteos ordenados; dict vacio devuelve ``sin datos``."""
    parts = [f"{key}: {value}" for key, value in sorted(mapping.items())]
    return ", ".join(parts) if parts else "sin datos"


def _usage_lines(usage: Mapping[str, Any]) -> list[str]:
    """Lineas de uso registrado, gaps abiertos y entradas mas usadas."""
    lines = [
        (
            f"- **Uso registrado**: **{usage.get('total', 0)} consultas**"
            f" ({_counts(usage.get('by_outcome') or {})})."
        )
    ]
    gaps = list(usage.get("gaps") or [])
    if not gaps:
        lines.append("- **Gaps abiertos**: 0 gaps abiertos.")
    else:
        lines.append(
            f"- **Gaps abiertos**: {len(gaps)} (cerrar con fuente + feedback useful)."
        )
        lines.extend(
            f"  - `{gap.get('query', '')}` — {gap.get('note', '')}" for gap in gaps
        )
    top = list(usage.get("top_ids") or [])
    if top:
        items = ", ".join(
            f"{item.get('catalog_id')} ({item.get('usos')})" for item in top
        )
        lines.append(f"- **Mas usadas**: {items}.")
    return lines


def render_catalog_markdown(
    stats: Mapping[str, Any], usage: Mapping[str, Any]
) -> str:
    """Genera KNOWLEDGE_CATALOG.md con conteos vivos de stats y uso.

    Args:
        stats: Salida de ``KnowledgeCatalog.stats()``.
        usage: Salida de ``KnowledgeCatalog.usage_stats()``.

    Returns:
        Markdown determinista terminado en salto de linea.
    """
    bloque = [
        (
            f"- **{stats.get('total', 0)} entradas**: "
            f"{_counts(stats.get('by_kind') or {})}."
        ),
        (
            f"- **Grafo**: {stats.get('graph_nodes', 0)} nodos / "
            f"{stats.get('graph_edges', 0)} aristas."
        ),
        f"- Estados: {_counts(stats.get('by_status') or {})}.",
        *_usage_lines(usage),
    ]
    return _HEADER + "\n".join(bloque) + "\n" + _TAIL
