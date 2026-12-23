"""AdaptivePlanner PSMAS — mixin con phase scheduling y compresion.

Extraccion mecanica de los metodos PSMAS de la clase ``AdaptivePlanner``
del modulo original ``harness/orchestrator/adaptive_planner.py`` (sin
cambios de logica ni firmas).
"""

from __future__ import annotations

import logging
from typing import Any

from .constants import (
    ALWAYS_ACTIVE_AGENTS,
    PHASE_BUILDER,
    PHASE_GUARDIAN,
    PHASE_SCIENTIST,
    PSMAS_DEFAULT_WINDOW,
    PSMAS_MIN_AGENTS,
)
from .models import PhasePlan, PlanStrategy

logger = logging.getLogger(__name__)

_ESSENTIAL_KEYWORDS = (
    "task:", "goal:", "objective:", "output:", "result:",
    "decision:", "conclusion:", "summary:", "resumen:",
    "requerim", "requisito", "api:", "endpoint:",
    "error:", "warning:", "critical:", "importante:",
    "strategy:", "plan:", "status:", "progress:",
)


def _angular_distance(phase_a: float, phase_b: float) -> float:
    """Distancia angular circular minima entre dos fases en grados."""
    diff = abs(phase_a - phase_b) % 360.0
    return min(diff, 360.0 - diff)


def _phase_for_agent(agent: str, generic_index: int) -> tuple[float, bool]:
    """Devuelve fase angular del agente y si es generico (consume indice)."""
    agent_lower = agent.lower()
    if agent_lower in ALWAYS_ACTIVE_AGENTS:
        return PHASE_BUILDER, False
    if any(kw in agent_lower for kw in ("scientist", "research", "analyst")):
        return PHASE_SCIENTIST, False
    if any(kw in agent_lower for kw in ("guardian", "quality", "review", "audit")):
        return PHASE_GUARDIAN, False
    phases = (PHASE_BUILDER, PHASE_SCIENTIST, PHASE_GUARDIAN)
    return phases[generic_index % 3], True


class _PSMASMixin:
    """Mixin con los metodos de Phase-Scheduled Multi-Agent Systems."""

    def _apply_phase_scheduling(
        self,
        strategy: PlanStrategy,
        agents: list[str] | None,
        task_type: str,
    ) -> None:
        """Aplica phase scheduling PSMAS si hay suficientes agentes."""
        if not agents or len(agents) < PSMAS_MIN_AGENTS:
            self._phase_plan = PhasePlan()
            return
        if strategy in (PlanStrategy.HYBRID, PlanStrategy.FAN_OUT_FAN_IN):
            self._phase_plan = PhasePlan(
                agent_phases=self._assign_agent_phases(agents, task_type),
                task_type=task_type,
            )
            logger.info(
                "PSMAS: phase plan asignado para %d agentes "
                "(estrategia=%s, tipo=%s)",
                len(agents), strategy.value, task_type,
            )
        else:
            self._phase_plan = PhasePlan(
                agent_phases={a: 0.0 for a in agents},
                task_type=task_type,
            )

    def _assign_agent_phases(
        self,
        agents: list[str],
        task_type: str,
    ) -> dict[str, float]:
        """Asigna fase angular (0-360 grados) a cada agente segun PSMAS."""
        phases: dict[str, float] = {}
        if not agents:
            return phases
        generic_idx = 0
        for agent in agents:
            phase, is_generic = _phase_for_agent(agent, generic_idx)
            phases[agent] = phase
            if is_generic:
                generic_idx += 1
        return phases

    def _closest_agent(self, agents: list[str], phase_degrees: float) -> str:
        """Devuelve el agente con menor distancia angular a la fase actual."""
        return min(
            agents,
            key=lambda a: _angular_distance(
                self._phase_plan.agent_phases.get(a, 0.0), phase_degrees
            ),
        )

    def _add_builder_agents(
        self, agents: list[str], active: list[str], seen: set[str]
    ) -> None:
        """Anade agentes en fase 0 que no esten ya activos."""
        for agent in agents:
            if agent in seen:
                continue
            if self._phase_plan.agent_phases.get(agent, 0.0) == PHASE_BUILDER:
                active.append(agent)
                seen.add(agent)

    def get_active_agents(
        self,
        agents: list[str],
        phase_degrees: float,
        window: float = PSMAS_DEFAULT_WINDOW,
    ) -> list[str]:
        """Retorna agentes dentro de la ventana angular desde phase_degrees."""
        if not agents:
            return []
        if not self._phase_plan.agent_phases:
            return agents
        active: list[str] = []
        seen: set[str] = set()
        for agent in agents:
            agent_phase = self._phase_plan.agent_phases.get(agent, 0.0)
            if _angular_distance(agent_phase, phase_degrees) <= window:
                active.append(agent)
                seen.add(agent)
        self._add_builder_agents(agents, active, seen)
        if not active:
            active.append(self._closest_agent(agents, phase_degrees))
        logger.debug(
            "PSMAS get_active_agents: phase=%s, window=%s, "
            "activos=%d/%d",
            phase_degrees, window, len(active), len(agents),
        )
        return active

    def _compress_lines(self, lines: list[str]) -> str:
        """Combina encabezados y lineas esenciales en un resumen comprimido."""
        essential_lines: list[str] = []
        header_lines: list[str] = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith(("###", "===")):
                header_lines.append(stripped)
                continue
            if any(kw in stripped.lower() for kw in _ESSENTIAL_KEYWORDS):
                essential_lines.append(stripped)
        return "\n".join(header_lines + essential_lines)

    def compress_context_for_idle(
        self,
        agent_id: str,
        context: str,
        target_tokens: int,
    ) -> str:
        """Comprime el contexto para agentes inactivos (solo envian resumen)."""
        if not context:
            return ""
        estimated_tokens = max(1, len(context) // 4)
        if estimated_tokens <= target_tokens:
            return context
        lines = context.split("\n")
        compressed = self._compress_lines(lines)
        if len(compressed) // 4 > target_tokens:
            char_limit = target_tokens * 4
            compressed = compressed[:char_limit] + (
                "\n[...truncated for idle agent...]"
            )
        if not compressed.strip():
            meaningful = [line for line in lines if line.strip()][
                :max(3, target_tokens // 10)
            ]
            compressed = "\n".join(meaningful)
        logger.debug(
            "PSMAS compress_context: agente=%s, %d → %d tokens (objetivo=%d)",
            agent_id, estimated_tokens, max(1, len(compressed) // 4),
            target_tokens,
        )
        return compressed

    def get_phase_plan(self) -> dict[str, Any]:
        """
        Obtiene el plan de fases PSMAS actual.

        Returns:
            Dict con agent_phases, task_type, window, created_at.
            Vacío si no hay phase scheduling activo.
        """
        return self._phase_plan.to_dict()
