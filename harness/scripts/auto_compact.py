#!/usr/bin/env python3
"""Auto-Compact — Automatic context compaction pipeline.

Auto-Compact — Automatic context compaction pipeline.

Inspirado en Anthropic context engineering (Sep 2025):
Cuando el contexto se acumula, comprime automaticamente
agrupando entries similares y reemplazandolas con summaries.

Uso:
    python harness/scripts/auto_compact.py                # Compactar
    python harness/scripts/auto_compact.py --dry-run      # Preview
    python harness/scripts/auto_compact.py --watch        # Modo watch (cada 4h)
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent))
from harness.evolve_loop.cognition_sync import CognitionSync
from harness.memory_rag.lance_vector_store import LanceVectorStore

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

COGNITION_COLLECTION = "asi_cognition_store"
MAX_ENTRIES_BEFORE_COMPACT = 30
EMBEDDING_DIM = 384


def _parse_cognition_entries(
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Extrae metadatos (parseando JSON si hace falta) de cada resultado."""
    entries: list[dict[str, Any]] = []
    for r in results:
        meta = r.get("metadata", {})
        if isinstance(meta, str):
            import json
            try:
                meta = json.loads(meta)
            except Exception as _exc:  # noqa: BLE001
                logger.warning("auto_compact: %s", _exc)
                meta = {}
        entries.append(meta)
    return entries


def _group_entries_by_domain(
    entries: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    """Agrupa entries por dominio usando 'general' como defecto."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in entries:
        groups[entry.get("domain", "general")].append(entry)
    return groups


def _collect_compaction_data(
    compress: list[dict[str, Any]],
) -> tuple[set, list, list]:
    """Recolecta tags, scores y snippets de las entradas a comprimir."""
    tags_all: set = set()
    scores = []
    snippets = []
    for entry in compress:
        content = entry.get("content", "")
        if isinstance(content, str) and content:
            snippets.append(content[:150])
        for tag in entry.get("tags", []):
            if isinstance(tag, str):
                tags_all.add(tag)
        metrics = entry.get("metrics", {})
        if isinstance(metrics, dict):
            s = metrics.get("overall_score", 0)
            if isinstance(s, (int, float)):
                scores.append(s)
    return tags_all, scores, snippets


def _build_compaction_summary(
    domain: str,
    compress: list[dict[str, Any]],
    tags_all: set,
    scores: list,
    snippets: list,
) -> tuple[str, float]:
    """Construye el resumen textual y el score promedio del grupo."""
    avg_score = sum(scores) / len(scores) if scores else 0
    tags_str = ", ".join(sorted(tags_all)[:8])
    snippets_str = "\n".join(snippets[:3])
    summary = (
        f"[COMPACTED] {len(compress)} entries from '{domain}'\n"
        f"Score: {avg_score:.2f}\n"
        f"Tags: {tags_str}\n"
        f"---\n{snippets_str}"
    )
    return summary, avg_score


def _write_compacted_group(
    domain: str,
    group: list[dict[str, Any]],
    keep: list[dict[str, Any]],
    compress: list[dict[str, Any]],
    cognition: CognitionSync,
    stats: dict[str, Any],
) -> None:
    """Crea el resumen compactado en cognition y actualiza estadisticas."""
    tags_all, scores, snippets = _collect_compaction_data(compress)
    summary, avg_score = _build_compaction_summary(
        domain, compress, tags_all, scores, snippets
    )
    cognition.add_lesson(
        title=f"[COMPACTED] {domain}: {len(compress)} entries",
        content=summary,
        domain=domain,
        tags=list(tags_all | {"compacted"}),
        metrics={
            "compacted_entries": len(compress),
            "avg_score": round(avg_score, 4),
            "original_count": len(group),
            "kept_count": len(keep),
        },
    )
    stats["entries_compressed"] += len(compress)
    logger.info(
        "  '%s': %d entries compacted -> summary created",
        domain, len(compress),
    )


def _process_domain_group(
    domain: str,
    group: list[dict[str, Any]],
    cognition: CognitionSync,
    stats: dict[str, Any],
    dry_run: bool,
) -> None:
    """Compacta un grupo de dominio si supera el umbral permitido."""
    if len(group) < MAX_ENTRIES_BEFORE_COMPACT or domain == "nudge.auto":
        return
    stats["groups_found"] += 1
    sorted_group = sorted(
        group, key=lambda e: e.get("created_at", ""), reverse=True
    )
    keep = sorted_group[:10]
    compress = sorted_group[10:]
    if dry_run:
        logger.info(
            "  [DRY-RUN] '%s': %d entries (%d compressible)",
            domain, len(group), len(compress),
        )
        return
    _write_compacted_group(domain, group, keep, compress, cognition, stats)


def compact_cognition_store(
    store: LanceVectorStore,
    cognition: CognitionSync,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Agrupa entries por dominio, comprime grupos grandes con summary."""
    stats: dict[str, Any] = {"groups_found": 0, "entries_compressed": 0}
    dummy = np.zeros(EMBEDDING_DIM, dtype=np.float32)
    try:
        results = store.search(COGNITION_COLLECTION, dummy, top_k=500)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Error searching cognition store: %s", exc)
        return stats
    if not results:
        logger.info("Cognition store empty.")
        return stats
    entries = _parse_cognition_entries(results)
    groups = _group_entries_by_domain(entries)
    for domain, group in sorted(groups.items()):
        _process_domain_group(domain, group, cognition, stats, dry_run)
    return stats


def main():
    parser = argparse.ArgumentParser(description="Auto-Compact cognition store")
    parser.add_argument("--dry-run", action="store_true", help="Preview")
    parser.add_argument("--watch", action="store_true", help="Watch mode (4h)")
    parser.add_argument("--interval", type=int, default=4, help="Hours (default: 4)")
    args = parser.parse_args()

    store = LanceVectorStore()
    cognition = CognitionSync(vector_store=store)

    if args.watch:
        logger.info("Auto-Compact watch mode (every %dh)", args.interval)
        while True:
            stats = compact_cognition_store(store, cognition, dry_run=False)
            if stats.get("entries_compressed", 0) > 0:
                logger.info("Compacted %d entries", stats["entries_compressed"])
            time.sleep(args.interval * 3600)

    stats = compact_cognition_store(store, cognition, dry_run=args.dry_run)
    msg = (
        f"Dry-run: {stats['groups_found']} groups" if args.dry_run
        else f"Compacted {stats['entries_compressed']} entries across {stats['groups_found']} groups"
    )
    logger.info(msg)


if __name__ == "__main__":
    main()
