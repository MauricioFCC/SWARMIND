"""Health checks mixin — liveness y readiness de ``AgentHealthChecker``.

Extraccion mecanica del modulo original
``harness/orchestrator/health.py`` (sin cambios de logica ni firmas).
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np

from .models import HealthStatus

logger = logging.getLogger("harness.orchestrator.health")


class _ChecksMixin:
    """Mixin con los checks fisicos (liveness/readiness)."""

    _store: Any

    if TYPE_CHECKING:
        def get_hardware_info(self) -> dict[str, Any]:
            """Devuelve informacion de hardware (declaracion para tipado)."""
            ...

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def check_liveness(self) -> HealthStatus:
        """
        Nivel 1: Liveness Check.

        Verifica que el sistema base responda:
          - Importaciones basicas funcionan
          - Directorios esenciales existen
          - Modulos core cargan correctamente
        """
        issues, base = self._collect_liveness_issues()

        healthy = len(issues) == 0
        return HealthStatus(
            healthy=healthy,
            level="liveness",
            status="ok" if healthy else "critical",
            message="Sistema vivo" if healthy else f"Issues: {'; '.join(issues)}",
            details={
                "issues": issues,
                "base_path": str(base),
                "hardware": self.get_hardware_info(),
            },
        )

    def _collect_liveness_issues(self) -> tuple[list[str], Path]:
        """Ejecuta los checks base de liveness y recolecta issues y ruta base."""
        issues: list[str] = []
        # Check 1: imports basicos
        try:
            from harness.orchestrator.agent_bus import AgentBus  # noqa
            from harness.orchestrator.task_planner import TaskPlanner  # noqa
        except ImportError as e:
            issues.append(f"ImportError: {e}")
        # Check 2: directorios esenciales (desde harness/)
        base = Path(__file__).resolve().parent.parent.parent  # harness/
        essential = [
            base / "orchestrator",
            base / "tests",
        ]
        for d in essential:
            if not d.exists():
                issues.append(f"Directorio faltante: {d}")
        return issues, base

    def check_readiness(self) -> HealthStatus:
        """
        Nivel 2: Readiness Check.

        Verifica que el sistema pueda procesar tareas (TaskPlanner, agentes,
        skills y LanceDB si aplica).
        """
        issues: list[str] = []
        subtask_count = self._check_readiness_planner(issues)
        agent_count = self._check_readiness_agents(issues)
        db_ok = self._check_readiness_db(issues)

        healthy = len(issues) == 0 and agent_count >= 5 and subtask_count > 0
        return HealthStatus(
            healthy=healthy,
            level="readiness",
            status="ok" if healthy else "degraded" if agent_count > 0 else "critical",
            message=(
                f"{agent_count} agents, {subtask_count} subtask templates"
                if healthy else f"Issues: {'; '.join(issues)}"
            ),
            details={
                "agents_available": agent_count,
                "subtask_templates": subtask_count,
                "database_ok": db_ok,
                "issues": issues,
            },
        )

    def _check_readiness_planner(self, issues: list[str]) -> int:
        """Verifica TaskPlanner basico y retorna el numero de subtasks."""
        try:
            from harness.orchestrator.task_planner import TaskPlanner
            planner = TaskPlanner()
            plan = planner.decompose("test health check")
            return len(plan.subtasks)
        except Exception as e:  # noqa: BLE001
            issues.append(f"TaskPlanner error: {e}")
            return 0

    def _check_readiness_agents(self, issues: list[str]) -> int:
        """Verifica agentes disponibles y retorna la cantidad descubierta."""
        try:
            from harness.orchestrator.agent_discovery import discover_agents_recursive
            agents = discover_agents_recursive()
            return len(agents)
        except Exception as e:  # noqa: BLE001
            issues.append(f"Agent discovery error: {e}")
            return 0

    def _check_readiness_db(self, issues: list[str]) -> bool:
        """Verifica el store vectorial configurado y retorna si responde."""
        if self._store is None:
            return False
        try:
            dummy_vec = np.zeros(384, dtype=np.float32)
            self._store.search("health_check", dummy_vec, top_k=1)
            return True
        except Exception as e:  # noqa: BLE001
            issues.append(f"LanceDB error: {e}")
            return False
