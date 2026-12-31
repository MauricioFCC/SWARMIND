"""Mixin de poda de agentes auto-generados bajo rendimiento.

WHAT: metodos de ``AgentPruner`` que evaluan uso y eliminan perfiles.
WHY: separar la poda de la fachada y mantener hooks parcheables.
WHERE: heredado por ``AgentPruner`` en ``agent_builder``.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, cast

import numpy as np

from harness.evolve_loop.agent_builder_support import (
    AGENT_WORKSPACE_COLLECTION,
    MAX_AGENT_AGE_DAYS,
    MIN_AVG_SCORE,
    _summarize_usage,
    _time_since_last_use,
)

logger = logging.getLogger("harness.evolve_loop.agent_builder")


class _AgentPrunerMixin:
    """Evaluacion de uso y poda de agentes auto-generados."""

    _store: Any
    _stats: dict[str, Any]

    if TYPE_CHECKING:
        def _embedding_dim(self) -> int: ...

        @staticmethod
        def _list_auto_agents() -> list[Path] | None: ...

    # Roles que nunca se prunean
    PROTECTED_ROLES: ClassVar[set[str]] = {
        "coordinator",
        "builder",
        "scientist",
        "guardian",
        "evolve",
    }

    def prune_underperforming(self, dry_run: bool = False) -> list[str]:
        """
        Elimina agentes auto-generados que no cumplen los thresholds.
        
        Args:
            dry_run: Si True, solo muestra que se eliminaria sin hacerlo.
        
        Returns:
            Lista de agentes eliminados (o por eliminar en dry-run).
        """
        auto_agents = self._list_auto_agents()
        if auto_agents is None:
            return []

        usage = self._get_agent_usage(auto_agents)
        pruned: list[str] = []
        for agent_file in auto_agents:
            agent_name = agent_file.stem
            if agent_name in self.PROTECTED_ROLES:
                self._stats["protected"] += 1
                continue
            reasons = self._prune_reasons(usage.get(agent_name, {}))
            if reasons:
                pruned.append(agent_name)
                self._prune_agent(agent_file, reasons, dry_run)

        self._log_prune_summary(pruned, len(auto_agents), dry_run)
        return pruned

    @staticmethod
    def _prune_reasons(info: dict[str, Any]) -> list[str]:
        """Determina los motivos por los que un agente debe prunearse.

        Args:
            info: Metricas de uso del agente (last_used, avg_score, task_count).

        Returns:
            Lista de motivos; vacia si el agente no debe prunearse.
        """
        reasons: list[str] = []
        last_used = info.get("last_used", "")
        avg_score = info.get("avg_score", 0.0)
        task_count = info.get("task_count", 0)

        if last_used:
            age = _time_since_last_use(last_used)
            if age is not None and age > timedelta(days=MAX_AGENT_AGE_DAYS):
                reasons.append(f"not used in {age.days}d (> {MAX_AGENT_AGE_DAYS}d)")
        elif task_count == 0:
            reasons.append("never used")

        if task_count > 0 and avg_score < MIN_AVG_SCORE and avg_score > 0:
            reasons.append(f"low avg score ({avg_score:.2f} < {MIN_AVG_SCORE})")

        return reasons

    def _prune_agent(
        self, agent_file: Path, reasons: list[str], dry_run: bool
    ) -> None:
        """Elimina (o simula eliminar) un agente bajo rendimiento.

        Args:
            agent_file: Archivo .md del agente a podar.
            reasons: Motivos del pruneo, usados en el log.
            dry_run: Si True, solo registra la accion sin borrar archivos.
        """
        agent_name = agent_file.stem
        reason_str = ", ".join(reasons)

        if dry_run:
            logger.info("[DRY-RUN] Would prune '%s': %s", agent_name, reason_str)
            return

        try:
            agent_file.unlink()
            # Also remove .agent.min.md if exists
            min_file = agent_file.with_suffix(".agent.min.md")
            if min_file.exists():
                min_file.unlink()
            logger.info("Pruned agent '%s': %s", agent_name, reason_str)
            self._stats["pruned"] += 1
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to prune '%s': %s", agent_name, exc)
            self._stats["errors"] += 1

    @staticmethod
    def _log_prune_summary(pruned: list[str], evaluated: int, dry_run: bool) -> None:
        """Registra el resumen de la poda de agentes.

        Args:
            pruned: Nombres de agentes podados (o por podar en dry-run).
            evaluated: Cantidad de agentes evaluados.
            dry_run: Si True, omite el log de resumen real.
        """
        if not dry_run and pruned:
            logger.info("Pruned %d agent(s): %s", len(pruned), ", ".join(pruned))
        elif not pruned:
            logger.info("No agents needed pruning (%d evaluated).", evaluated)

    def _get_agent_usage(
        self, agent_files: list[Path],
    ) -> dict[str, dict[str, Any]]:
        """Obtiene metricas de uso para cada agente desde agent_workspace_logs.

        Args:
            agent_files: Archivos de agente a consultar.

        Returns:
            Dict {agent_name: {last_used, task_count, avg_score}}.
        """
        usage: dict[str, dict[str, Any]] = {}
        for agent_file in agent_files:
            agent_name = agent_file.stem
            usage[agent_name] = {
                "last_used": "",
                "task_count": 0,
                "avg_score": 0.0,
            }
            try:
                results = self._search_agent_logs(agent_name)
            except Exception as _exc:  # noqa: BLE001
                logger.warning("agent_builder: %s", _exc)
                continue
            usage[agent_name].update(_summarize_usage(results))

        return usage

    def _search_agent_logs(self, agent_name: str) -> list[dict[str, Any]]:
        """Consulta los workspace logs asociados a un agente.

        Args:
            agent_name: Nombre del agente (sin extension).

        Returns:
            Lista de resultados crudos del vector store.
        """
        dummy = np.zeros(self._embedding_dim(), dtype=np.float32)
        return cast(
            list[dict[str, Any]],
            self._store.search(
                AGENT_WORKSPACE_COLLECTION, dummy, top_k=100,
                filters={"to_agent": f"@{agent_name}"},
            ),
        )

    def get_stats(self) -> dict[str, Any]:
        """Return pruner statistics."""
        return dict(self._stats)
