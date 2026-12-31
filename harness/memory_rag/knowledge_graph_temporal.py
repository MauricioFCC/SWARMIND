"""Bietemporalidad de aristas del KnowledgeGraph (Zep/Graphiti).

WHAT: aristas con ``valid_from``/``valid_until`` y ``superseded_at``; las
invalidaciones preservan la arista como historial y el retrieval solo ve
aristas vigentes. WHERE: ``harness/memory_rag/knowledge_graph_temporal.py``.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import networkx as nx


def _now_iso() -> str:
    """Instante UTC ISO-8601 para las marcas temporales de aristas."""
    return datetime.now(UTC).isoformat()


class GraphTemporalMixin:
    """Metodos bi-temporales; requieren ``self._graph`` y ``_ensure_node``."""

    _graph: Any
    _ensure_node: Any

    def connect(
        self,
        source: str,
        target: str,
        relation: str,
        weight: float = 1.0,
        metadata: dict[str, Any] | None = None,
        valid_from: str | None = None,
        valid_until: str | None = None,
    ) -> None:
        """Conecta nodos (idempotente en aristas activas) con validez temporal."""
        self._ensure_node(source)
        self._ensure_node(target)
        if self._has_relation(source, target, relation):
            return
        now = _now_iso()
        self._graph.add_edge(
            source,
            target,
            relation=relation,
            weight=weight,
            metadata=metadata or {},
            created_at=now,
            valid_from=valid_from or now,
            valid_until=valid_until,
            superseded_at=None,
        )

    def _has_relation(self, source: str, target: str, relation: str) -> bool:
        """True si existe una arista ACTIVA ``source->target`` con esa relacion."""
        if not self._graph.has_edge(source, target):
            return False
        return any(
            data.get("relation") == relation and not data.get("valid_until")
            for data in self._graph[source][target].values()
        )

    def invalidate_edge(
        self,
        source: str,
        target: str,
        relation: str,
        valid_until: str | None = None,
    ) -> bool:
        """Marca ``valid_until``/``superseded_at`` en aristas activas de la relacion."""
        if not self._graph.has_edge(source, target):
            return False
        now = _now_iso()
        limite = valid_until or now
        cambiado = False
        for data in self._graph[source][target].values():
            if data.get("relation") == relation and not data.get("valid_until"):
                data["valid_until"] = limite
                data["superseded_at"] = now
                cambiado = True
        return cambiado

    def supersede_outgoing(
        self, source: str, relation: str | None = None, now: str | None = None
    ) -> int:
        """Invalida aristas salientes activas (todas o de una relacion)."""
        if not self._graph.has_node(source):
            return 0
        stamp = now or _now_iso()
        changed = 0
        for _, _, data in list(self._graph.out_edges(source, data=True)):
            if relation and data.get("relation") != relation:
                continue
            if data.get("valid_until"):
                continue
            data["valid_until"] = stamp
            data["superseded_at"] = stamp
            changed += 1
        return changed

    def active_view(self) -> Any:
        """Copia del grafo con solo aristas vigentes (sin ``valid_until``)."""
        view = nx.MultiDiGraph()
        view.add_nodes_from(self._graph.nodes(data=True))
        for src, dst, key, data in self._graph.edges(keys=True, data=True):
            if not data.get("valid_until"):
                view.add_edge(src, dst, key=key, **data)
        return view

    def _active_relation(self, source: str, target: str) -> str | None:
        """Relacion de la primera arista activa entre dos nodos (o None)."""
        edge_data = self._graph.get_edge_data(source, target) or {}
        for data in edge_data.values():
            if not data.get("valid_until"):
                return str(data.get("relation", "unknown"))
        return None
