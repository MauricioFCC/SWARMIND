"""Helpers de soporte para las estrategias de debate (submodulo de strategies).

Extraido de ``strategies.py`` para mantener el modulo principal por debajo de
500 lineas. ``_StrategiesMixin`` hereda de ``_StrategySupportMixin``, por lo
que la API y el comportamiento de las estrategias no cambian.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .models import (
    DebateResult,
    DebateRound,
    DebateStrategy,
    DispatchFn,
)


class _StrategySupportMixin:
    """Metodos auxiliares compartidos por CONSENSUS asincrono y CRITIQUE."""

    if TYPE_CHECKING:
        async def _run_async_dispatch(
            self,
            agent: str,
            task: str,
            dispatch_fn: DispatchFn,
            context: dict[str, Any],
        ) -> str: ...

        def _log_agent_message(
            self,
            session_id: str,
            agent: str,
            task: str,
            output: str,
            round_num: int,
            phase: str = "contribution",
        ) -> None: ...

        def _compute_agreement(self, outputs: dict[str, str]) -> float: ...

        def _synthesize_answers(self, outputs: dict[str, str]) -> str: ...

        def _critique_addressed(
            self, original: str, refined: str, critique: str
        ) -> bool: ...

    def _average_round_confidence(
        self, rounds: list[DebateRound], fallback: float
    ) -> float:
        """Promedia la confianza de las rondas o usa el fallback."""
        if not rounds:
            return fallback
        return sum(r.confidence for r in rounds) / len(rounds)

    def _build_consensus_contexts(
        self, round_num: int, agents: list[str], all_outputs: dict[str, str]
    ) -> list[dict[str, Any]]:
        """Construye un contexto de consenso por agente para la ronda."""
        phase = "independent_answer" if round_num == 1 else "conference_vote"
        return [
            {
                "strategy": DebateStrategy.CONSENSUS.value,
                "round": round_num,
                "previous_outputs": dict(all_outputs),
                "feedback": {},
                "phase": phase,
            }
            for _ in agents
        ]

    async def _gather_consensus_responses(
        self,
        agents: list[str],
        task: str,
        dispatch_fn: DispatchFn,
        contexts: list[dict[str, Any]],
    ) -> list[Any]:
        """Ejecuta en paralelo el dispatch de todos los agentes de la ronda."""
        import asyncio

        return await asyncio.gather(
            *[
                self._run_async_dispatch(agent, task, dispatch_fn, context)
                for agent, context in zip(agents, contexts)
            ],
            return_exceptions=True,
        )

    def _apply_consensus_responses(
        self,
        dr: DebateRound,
        agents: list[str],
        responses: list[Any],
        session_id: str,
        task: str,
        round_num: int,
        all_outputs: dict[str, str],
    ) -> None:
        """Registra respuestas exitosas en el DebateRound y all_outputs."""
        for agent, response in zip(agents, responses):
            if not isinstance(response, str):
                continue
            dr.agent_outputs[agent] = response
            all_outputs[agent] = response
            self._log_agent_message(
                session_id, agent, task, response, round_num=round_num,
            )

    async def _execute_consensus_round_async(
        self,
        round_num: int,
        task: str,
        agents: list[str],
        dispatch_fn: DispatchFn,
        session_id: str,
        all_outputs: dict[str, str],
    ) -> DebateRound | None:
        """Ejecuta una ronda asincrona de consenso completa."""
        contexts = self._build_consensus_contexts(round_num, agents, all_outputs)
        responses = await self._gather_consensus_responses(
            agents, task, dispatch_fn, contexts
        )
        dr = DebateRound(round_num=round_num)
        self._apply_consensus_responses(
            dr, agents, responses, session_id, task, round_num, all_outputs,
        )
        if not dr.agent_outputs:
            return None
        dr.confidence = self._compute_agreement(dict(dr.agent_outputs))
        dr.synthesis = self._synthesize_answers(dict(dr.agent_outputs))
        return dr

    async def _run_consensus_rounds_async(
        self,
        task: str,
        agents: list[str],
        max_rounds: int,
        dispatch_fn: DispatchFn,
        session_id: str,
        convergence_threshold: float,
    ) -> list[DebateRound]:
        """Ejecuta las rondas asincronas hasta agotar o converger."""
        rounds: list[DebateRound] = []
        all_outputs: dict[str, str] = {}
        for rnd in range(max_rounds):
            dr = await self._execute_consensus_round_async(
                rnd + 1, task, agents, dispatch_fn, session_id, all_outputs
            )
            if dr is None:
                break
            rounds.append(dr)
            if (
                len(dr.agent_outputs) == len(agents)
                and dr.confidence > convergence_threshold
            ):
                break
        return rounds

    def _build_async_consensus_result(
        self,
        task: str,
        agents: list[str],
        session_id: str,
        rounds: list[DebateRound],
        overall_confidence: float,
        convergence_threshold: float,
    ) -> DebateResult:
        """Construye el DebateResult final del consenso asincrono."""
        return DebateResult(
            session_id=session_id,
            task=task,
            strategy=DebateStrategy.CONSENSUS,
            rounds=rounds,
            final_answer=rounds[-1].synthesis if rounds else "",
            confidence=overall_confidence,
            agent_agreement=rounds[-1].confidence if rounds else 0.0,
            metadata={
                "num_agents": len(agents),
                "num_rounds": len(rounds),
                "agents": list(agents),
                "strategy": DebateStrategy.CONSENSUS.value,
                "async": True,
                "convergence_threshold": convergence_threshold,
            },
        )

    def _critique_roles(self, agents: list[str]) -> tuple[str, str, list[str]]:
        """Determina agente primario, critico y refinadores."""
        primary = agents[0]
        critic = agents[1] if len(agents) > 1 else agents[0]
        refiners = agents[2:] if len(agents) > 2 else []
        return primary, critic, refiners

    def _run_critique_round1(
        self,
        task: str,
        primary: str,
        dispatch_fn: DispatchFn,
        session_id: str,
    ) -> tuple[DebateRound, str]:
        """Ejecuta la ronda 1 de critica: respuesta primaria."""
        round1 = DebateRound(round_num=1)
        context = {
            "strategy": DebateStrategy.CRITIQUE.value,
            "round": 1,
            "previous_outputs": {},
            "feedback": {},
            "phase": "primary_answer",
        }
        primary_output = dispatch_fn(primary, task, context)
        round1.agent_outputs[primary] = primary_output
        self._log_agent_message(
            session_id, primary, task, primary_output, round_num=1,
            phase="primary",
        )
        round1.confidence = 0.5
        return round1, primary_output

    def _run_critique_round2(
        self,
        task: str,
        critic: str,
        primary_output: str,
        outputs_so_far: dict[str, str],
        feedback_so_far: dict[str, str],
        dispatch_fn: DispatchFn,
        session_id: str,
    ) -> DebateRound:
        """Ejecuta la ronda 2 de critica: critica del agente secundario."""
        round2 = DebateRound(round_num=2)
        context = {
            "strategy": DebateStrategy.CRITIQUE.value,
            "round": 2,
            "previous_outputs": dict(outputs_so_far),
            "feedback": {},
            "phase": "critique",
            "answer_to_review": primary_output,
        }
        critique = dispatch_fn(critic, task, context)
        round2.critique_feedback[critic] = critique
        feedback_so_far[critic] = critique
        self._log_agent_message(
            session_id, critic, task, critique, round_num=2, phase="critique",
        )
        round2.confidence = 0.4
        return round2

    def _build_critique_refine_context(
        self,
        primary_output: str,
        critic: str,
        outputs_so_far: dict[str, str],
        feedback_so_far: dict[str, str],
    ) -> dict[str, Any]:
        """Construye el contexto de refinamiento de la estrategia CRITIQUE."""
        return {
            "strategy": DebateStrategy.CRITIQUE.value,
            "round": 3,
            "previous_outputs": dict(outputs_so_far),
            "feedback": dict(feedback_so_far),
            "phase": "refinement",
            "original_answer": primary_output,
            "critique": feedback_so_far.get(critic, ""),
        }

    def _run_critique_round3(
        self,
        task: str,
        refiner: str,
        primary_output: str,
        critic: str,
        outputs_so_far: dict[str, str],
        feedback_so_far: dict[str, str],
        dispatch_fn: DispatchFn,
        session_id: str,
    ) -> DebateRound:
        """Ejecuta la ronda 3: refinamiento y chequeo de critica atendida."""
        round3 = DebateRound(round_num=3)
        context = self._build_critique_refine_context(
            primary_output, critic, outputs_so_far, feedback_so_far
        )
        refined = dispatch_fn(refiner, task, context)
        round3.agent_outputs[refiner] = refined
        outputs_so_far[refiner] = refined
        self._log_agent_message(
            session_id, refiner, task, refined, round_num=3, phase="refinement",
        )
        addressed = self._critique_addressed(
            primary_output, refined, feedback_so_far.get(critic, "")
        )
        round3.confidence = 0.7 if addressed else 0.4
        round3.synthesis = refined
        return round3

    def _run_critique_extra_rounds(
        self,
        task: str,
        max_rounds: int,
        critic: str,
        primary: str,
        refiners: list[str],
        primary_output: str,
        outputs_so_far: dict[str, str],
        feedback_so_far: dict[str, str],
        dispatch_fn: DispatchFn,
        session_id: str,
    ) -> tuple[list[DebateRound], bool]:
        """Ejecuta rondas opcionales 2 (critica) y 3 (refinamiento)."""
        extra: list[DebateRound] = []
        if max_rounds >= 2:
            extra.append(self._run_critique_round2(
                task, critic, primary_output, outputs_so_far,
                feedback_so_far, dispatch_fn, session_id,
            ))
        has_refinement = max_rounds >= 3 or bool(refiners)
        if has_refinement:
            refiner = refiners[0] if refiners else primary
            extra.append(self._run_critique_round3(
                task, refiner, primary_output, critic, outputs_so_far,
                feedback_so_far, dispatch_fn, session_id,
            ))
        return extra, has_refinement

    def _critique_final_answer(
        self,
        rounds: list[DebateRound],
        primary_output: str,
        has_refinement: bool,
    ) -> str:
        """Selecciona la respuesta final de la estrategia CRITIQUE."""
        if not has_refinement:
            return primary_output
        last = rounds[-1]
        first_key = next(iter(last.agent_outputs.keys()))
        return last.agent_outputs.get(first_key, last.synthesis or primary_output)

    def _build_critique_result(
        self,
        task: str,
        agents: list[str],
        session_id: str,
        rounds: list[DebateRound],
        primary: str,
        critic: str,
        final_answer: str,
        overall_confidence: float,
    ) -> DebateResult:
        """Construye el DebateResult final de la estrategia CRITIQUE."""
        return DebateResult(
            session_id=session_id,
            task=task,
            strategy=DebateStrategy.CRITIQUE,
            rounds=rounds,
            final_answer=final_answer,
            confidence=overall_confidence,
            agent_agreement=overall_confidence,
            metadata={
                "num_agents": len(agents),
                "num_rounds": len(rounds),
                "agents": list(agents),
                "primary_agent": primary,
                "critic_agent": critic,
                "strategy": DebateStrategy.CRITIQUE.value,
            },
        )
