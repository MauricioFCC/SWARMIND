"""Mixin Plan-and-Execute de ``DelegationEngine``.

WHAT: ``plan_task``, ``route_with_plan`` y ``get_plan_summary``.
WHY: separar la planificacion de la fachada sin ciclos de imports.
WHERE: heredado por ``DelegationEngine`` en ``delegation_engine``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from harness.orchestrator.task_planner import TaskPlan


class _DelegationPlanMixin:
    """Integracion Plan-and-Execute del motor de delegacion."""

    auto_route: Callable[[str], str]

    def plan_task(self, message: str) -> TaskPlan:
        """
        Decompose a user message into a structured execution plan.

        Uses TaskPlanner to produce a DAG of subtasks with dependencies,
        agent assignments, and expected outputs.

        Args:
            message: The user's request.

        Returns:
            A TaskPlan with subtasks organized by dependency level.
        """
        from harness.orchestrator.task_planner import TaskPlanner
        planner = TaskPlanner()
        return planner.decompose(message)

    def route_with_plan(self, message: str) -> dict[str, Any]:
        """
        Route a message AND return a structured execution plan.

        Args:
            message: The user's message.

        Returns:
            Dict with target_agent, plan, current_level, plan_summary y
            session_id.
        """
        from harness.orchestrator.task_planner import TaskPlanner
        planner = TaskPlanner()
        plan = planner.decompose(message)
        next_level = plan.get_next_level()
        target_agent = self.auto_route(message)
        current_level = self._current_level(next_level)
        return {
            "target_agent": target_agent,
            "plan": plan,
            "current_level": current_level,
            "plan_summary": plan.get_summary(),
            "session_id": plan.session_id,
        }

    @staticmethod
    def _current_level(next_level: list[Any]) -> list[dict[str, Any]]:
        """Convierte los subtasks del siguiente nivel a dicts serializables.

        Args:
            next_level: Subtasks listos para ejecucion inmediata.

        Returns:
            Lista de dicts con id, agent, description, expected_output y
            dependencies.
        """
        current_level: list[dict[str, Any]] = []
        for st in next_level:
            current_level.append({
                "id": st.id,
                "agent": st.agent,
                "description": st.description,
                "expected_output": st.expected_output,
                "dependencies": st.dependencies,
            })
        return current_level

    def get_plan_summary(self, message: str) -> str:
        """
        Get a human-readable plan summary without executing anything.

        Useful for showing the user what the system plans to do.

        Args:
            message: The user's request.

        Returns:
            Formatted string with the execution plan.
        """
        plan = self.plan_task(message)
        return plan.get_summary()
