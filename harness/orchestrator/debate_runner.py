"""
DebateRunner — logica de debate extraida de TaskOrchestrator (ADR-0017).

Contiene la logica autocontenida de ``run_debate`` y sus metodos
relacionados, delegando la ejecucion a DebateOrchestrator.

Uso:
    runner = DebateRunner(store, session_ctx, bus)
    result = runner.run_debate(session_id, task, agents, strategy, dispatch_fn)
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from harness.orchestrator.debate_orchestrator import (
    CONVERGENCE_THRESHOLD,
    DebateOrchestrator,
    DebateResult,
    DebateStrategy,
)
from harness.orchestrator.structured_log import StructuredLogRecord

logger = logging.getLogger(__name__)


class DebateRunner:
    """
    Ejecuta debates multi-agente delegando en DebateOrchestrator.

    Extraido de TaskOrchestrator para reducir el tamano del modulo
    principal (ADR-0017 / <900LC).

    Attributes:
        _store: LanceVectorStore opcional para persistencia.
        _session_ctx: SessionContext para acceso a sesiones activas.
        _bus: AgentBus o AsyncAgentBus para comunicacion entre agentes.
    """

    def __init__(self, store: Any, session_ctx: Any, bus: Any) -> None:
        """
        Args:
            store: LanceVectorStore o None. Se pasa a DebateOrchestrator.
            session_ctx: SessionContext para resolver sesiones.
            bus: AgentBus para logging de comunicacion entre agentes.
        """
        self._store = store
        self._session_ctx = session_ctx
        self._bus = bus

    def run_debate(
        self,
        session_id: str,
        task: str,
        agents: list[str] | None = None,
        strategy: str = "consensus",
        dispatch_fn: callable | None = None,
    ) -> DebateResult:
        """Ejecuta un debate multi-agente para una sesion con plantilla debate.

        Args:
            session_id: ID de la sesion activa.
            task: Tarea original a debatir.
            agents: Lista de agentes; si es None, se extraen del plan.
            strategy: ``'consensus'``, ``'critique'`` o ``'deliberation'``.
            dispatch_fn: Callable opcional para obtener respuestas.

        Returns:
            DebateResult con el resultado completo del debate.

        Raises:
            ValueError: Si la sesion ``session_id`` no existe.
        """
        agents, debate_strategy = self._prepare(session_id, agents, strategy)
        return self._execute_debate(
            session_id, task, agents, strategy, debate_strategy, dispatch_fn
        )

    def _execute_debate(
        self,
        session_id: str,
        task: str,
        agents: list[str],
        strategy: str,
        debate_strategy: DebateStrategy,
        dispatch_fn: Callable[..., Any] | None,
    ) -> DebateResult:
        """Crea el orquestador, ejecuta el debate y registra el resultado."""
        orch = DebateOrchestrator(vector_store=self._store)
        result = orch.debate(
            task=task,
            agents=agents,
            strategy=debate_strategy,
            dispatch_fn=dispatch_fn,
        )
        self._log_completed(session_id, strategy, agents, result)
        return result

    async def run_debate_async(
        self,
        session_id: str,
        task: str,
        agents: list[str] | None = None,
        strategy: str = "consensus",
        dispatch_fn: callable | None = None,
        convergence_threshold: float = CONVERGENCE_THRESHOLD,
    ) -> DebateResult:
        """Ejecuta un debate multi-agente por la ruta asincrona.

        Args:
            session_id: ID de la sesion activa.
            task: Tarea original a debatir.
            agents: Agentes; si es None se extraen del plan de la sesion.
            strategy: ``'consensus'``, ``'critique'`` o ``'deliberation'``.
            dispatch_fn: Callable opcional de dispatch.
            convergence_threshold: Umbral de convergencia del consenso.

        Returns:
            DebateResult con el resultado completo del debate.

        Raises:
            ValueError: Si la sesion ``session_id`` no existe.
        """
        return await self._run_debate_async(
            session_id, task, agents, strategy, dispatch_fn, convergence_threshold
        )

    async def _run_debate_async(
        self,
        session_id: str,
        task: str,
        agents: list[str] | None,
        strategy: str,
        dispatch_fn: Callable[..., Any] | None,
        convergence_threshold: float,
    ) -> DebateResult:
        """Prepara el debate async, lo ejecuta y registra su resultado."""
        agents, debate_strategy = self._prepare(session_id, agents, strategy)
        return await self._execute_debate_async(
            session_id, task, agents, strategy, debate_strategy,
            dispatch_fn, convergence_threshold,
        )

    async def _execute_debate_async(
        self,
        session_id: str,
        task: str,
        agents: list[str],
        strategy: str,
        debate_strategy: DebateStrategy,
        dispatch_fn: Callable[..., Any] | None,
        convergence_threshold: float,
    ) -> DebateResult:
        """Crea el orquestador, ejecuta el debate async y registra el resultado."""
        orch = DebateOrchestrator(vector_store=self._store)
        result = await orch.debate_async(
            task=task,
            agents=agents,
            strategy=debate_strategy,
            dispatch_fn=dispatch_fn,
            convergence_threshold=convergence_threshold,
        )
        self._log_completed(session_id, strategy, agents, result)
        return result

    def _prepare(
        self,
        session_id: str,
        agents: list[str] | None,
        strategy: str,
    ) -> tuple[list[str], DebateStrategy]:
        """
        Resuelve la sesion, los agentes y la estrategia de un debate.

        Args:
            session_id: ID de la sesion activa.
            agents: Agentes explicitos o None para extraerlos del plan.
            strategy: Nombre de estrategia (``consensus``/``critique``/
                ``deliberation``).

        Returns:
            Tupla ``(agents, debate_strategy)``.

        Raises:
            ValueError: Si la sesion ``session_id`` no existe.
        """
        session = self._require_session(session_id)
        resolved_agents = self._resolve_agents(agents, session)
        strategy_map = {
            "consensus": DebateStrategy.CONSENSUS,
            "critique": DebateStrategy.CRITIQUE,
            "deliberation": DebateStrategy.DELIBERATION,
        }
        return resolved_agents, strategy_map.get(strategy, DebateStrategy.CONSENSUS)

    def _require_session(self, session_id: str) -> Any:
        """Obtiene la sesion o lanza ValueError si no existe.

        Args:
            session_id: ID de la sesion activa.

        Returns:
            Sesion encontrada en SessionContext.

        Raises:
            ValueError: Si la sesion ``session_id`` no existe.
        """
        session = self._session_ctx.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found.")
        return session

    @staticmethod
    def _resolve_agents(agents: list[str] | None, session: Any) -> list[str]:
        """Devuelve los agentes explicitos o los extraidos del plan.

        Args:
            agents: Agentes explicitos o None.
            session: Sesion con plan de subtasks.

        Returns:
            Lista de agentes sin ``coordinator``.
        """
        if agents is not None:
            return agents
        return sorted({
            st.agent for st in session.plan.subtasks
            if st.agent != "coordinator"
        })

    def _log_completed(
        self,
        session_id: str,
        strategy: str,
        agents: list[str],
        result: DebateResult,
    ) -> None:
        """Registra en el log estructurado el resultado de un debate."""
        StructuredLogRecord.info(
            "debate_completed",
            message=(
                f"Debate completado para sesion {session_id}: "
                f"confianza={result.confidence:.2f}, "
                f"acuerdo={result.agent_agreement:.2f}"
            ),
            session_id=session_id,
            strategy=strategy,
            agents=agents,
            confidence=round(result.confidence, 4),
            agreement=round(result.agent_agreement, 4),
            num_rounds=len(result.rounds),
        )
