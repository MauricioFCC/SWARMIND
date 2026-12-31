"""Consultas y reportes KPI (extraccion mecanica).

Mixin privado con rankings de agentes y skills, historial de
sesiones y resumen ejecutivo para dashboard.
"""
from __future__ import annotations

import json
import logging
from itertools import starmap
from typing import Any, cast

import numpy as np

from .constants import (
    COLL_AGENT_PERFORMANCE,
    COLL_SESSION_KPIS,
    COLL_SKILL_EFFECTIVENESS,
)

logger = logging.getLogger(__name__)


def _decode_meta(record: dict[str, Any]) -> dict[str, Any]:
    """Decodifica la metadata JSON del registro.

    Args:
        record: Registro crudo con posible clave ``metadata``.

    Returns:
        Metadata como dict (vacio si era JSON invalido).
    """
    meta = record.get("metadata", {})
    if isinstance(meta, str):
        try:
            meta = json.loads(meta)
        except (json.JSONDecodeError, TypeError):
            meta = {}
    return cast(dict[str, Any], meta)


def _accumulate_agent_stat(agent_stats: dict[str, dict[str, Any]], record: dict[str, Any]) -> None:
    """Acumula contadores de un registro en las estadisticas por agente.

    Args:
        agent_stats: Diccionario acumulador por nombre de agente.
        record: Registro de performance de un agente.
    """
    meta = _decode_meta(record)
    name = record.get("agent_name", meta.get("agent_name", "unknown"))
    stats = agent_stats.setdefault(name, {
        "agent_name": name,
        "total_sessions": 0,
        "total_subtasks": 0,
        "total_success": 0,
        "total_errors": 0,
        "total_duration_ms": 0.0,
    })
    stats["total_sessions"] += 1
    stats["total_subtasks"] += record.get("subtask_count", 0)
    stats["total_success"] += record.get("success_count", 0)
    stats["total_errors"] += record.get("error_count", 0)
    stats["total_duration_ms"] += record.get("total_duration_ms", 0.0)


def _agent_ranking_row(name: str, stats: dict[str, Any]) -> dict[str, Any]:
    """Construye la fila de ranking con las tasas derivadas de un agente.

    Args:
        name: Nombre del agente.
        stats: Contadores acumulados del agente.

    Returns:
        Dict con tasas de exito, error y duracion media.
    """
    total = stats["total_subtasks"]
    sessions = stats["total_sessions"]
    avg_duration = round(stats["total_duration_ms"] / sessions, 2) if sessions > 0 else 0.0
    return {
        "agent_name": name,
        "total_sessions": sessions,
        "total_subtasks": total,
        "success_rate": round(stats["total_success"] / total, 4) if total > 0 else 0.0,
        "error_rate": round(stats["total_errors"] / total, 4) if total > 0 else 0.0,
        "avg_duration_per_session_ms": avg_duration,
    }


def _skill_ranking_row(record: dict[str, Any]) -> dict[str, Any]:
    """Construye una fila de ranking de skill desde un registro.

    Args:
        record: Registro de efectividad de skill.

    Returns:
        Dict con nombre, dominio, agente y metricas de uso.
    """
    meta = _decode_meta(record)
    return {
        "skill_name": record.get("skill_name", meta.get("skill_name", "")),
        "domain": record.get("domain", meta.get("domain", "")),
        "agent": record.get("agent", meta.get("agent", "")),
        "use_count": record.get("use_count", 0),
        "success_rate": record.get("success_rate", 0.0),
        "avg_duration_ms": record.get("avg_duration_ms", 0.0),
        "promotion_count": record.get("promotion_count", 0),
    }


def _session_history_row(record: dict[str, Any]) -> dict[str, Any]:
    """Construye una fila de historial con los KPIs de una sesion.

    Args:
        record: Registro de KPI de sesion.

    Returns:
        Dict con los campos de la sesion.
    """
    return {
        "session_id": record.get("session_id", ""),
        "task": record.get("task", ""),
        "project": record.get("project", ""),
        "status": record.get("status", ""),
        "total_duration_ms": record.get("total_duration_ms", 0.0),
        "total_subtasks": record.get("total_subtasks", 0),
        "total_errors": record.get("total_errors", 0),
        "success_rate": record.get("success_rate", 0.0),
        "levels_completed": record.get("levels_completed", 0),
        "agents_involved": record.get("agents_involved", 0),
        "complexity": record.get("complexity", ""),
    }


class _ReportingMixin:
    """Metodos de consulta/reporte de AgentKpiTracker."""

    def _search_collection(self, collection: str, top_k: int) -> list[dict[str, Any]]:
        """Busca registros en una coleccion KPI (lista vacia si falla).

        Args:
            collection: Nombre de la coleccion KPI.
            top_k: Maximo de resultados a pedir.

        Returns:
            Lista de registros encontrados.
        """
        try:
            results = self._store.search(
                collection,
                query_vector=np.zeros(self._config.embedding_dim, dtype=np.float32),
                top_k=top_k,
            )
            return cast(list[dict[str, Any]], results)
        except Exception:  # noqa: BLE001
            return []

    def get_agent_rankings(
        self, top_n: int = 10, min_sessions: int = 1,
    ) -> list[dict[str, Any]]:
        """
        Obtiene ranking de agentes por success_rate.

        Returns:
            Lista de dicts con: agent_name, avg_success_rate, total_sessions, ...
        """
        results = self._search_collection(COLL_AGENT_PERFORMANCE, 100)
        agent_stats: dict[str, dict[str, Any]] = {}
        for r in results:
            _accumulate_agent_stat(agent_stats, r)
        rankings = list(starmap(_agent_ranking_row, agent_stats.items()))
        rankings.sort(key=lambda x: x["success_rate"], reverse=True)
        return [r for r in rankings if r["total_sessions"] >= min_sessions][:top_n]

    def get_skill_rankings(self, top_n: int = 10) -> list[dict[str, Any]]:
        """
        Obtiene ranking de skills por uso y efectividad.

        Returns:
            Lista de dicts con: skill_name, domain, use_count, success_rate, ...
        """
        results = self._search_collection(COLL_SKILL_EFFECTIVENESS, 100)
        rankings = [_skill_ranking_row(r) for r in results]
        rankings.sort(key=lambda x: x["use_count"], reverse=True)
        return rankings[:top_n]

    def get_session_history(
        self, limit: int = 20, status: str | None = None,
    ) -> list[dict[str, Any]]:
        """
        Obtiene historial de sesiones con sus KPIs.

        Args:
            limit: Máximo de sesiones a retornar.
            status: Filtrar por estado ("completed", "failed", etc.).

        Returns:
            Lista de dicts con KPIs de sesión.
        """
        results = self._search_collection(COLL_SESSION_KPIS, limit * 2)
        sessions = []
        for r in results:
            if status and r.get("status", "") != status:
                continue
            sessions.append(_session_history_row(r))
        sessions.sort(key=lambda x: x.get("total_duration_ms", 0), reverse=True)
        return sessions[:limit]

    def get_dashboard_summary(self) -> dict[str, Any]:
        """
        Obtiene un resumen ejecutivo para dashboard.

        Returns:
            Dict con métricas globales del sistema.
        """
        agent_rankings = self.get_agent_rankings(top_n=5)
        skill_rankings = self.get_skill_rankings(top_n=5)
        recent_sessions = self.get_session_history(limit=5)

        return {
            "total_agents_tracked": len(agent_rankings),
            "top_agents": agent_rankings[:3],
            "total_skills_tracked": len(skill_rankings),
            "top_skills": skill_rankings[:3],
            "recent_sessions": recent_sessions,
        }
