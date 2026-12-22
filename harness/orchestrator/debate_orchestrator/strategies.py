"""Estrategias de debate multi-agente (extraccion mecanica).

Mixin privado con la implementacion de las estrategias CONSENSUS,
CRITIQUE y DELIBERATION, incluyendo la variante asincrona (PaCoRe).
"""
from __future__ import annotations

from typing import Any

from .models import (
    CONVERGENCE_THRESHOLD,
    DEFAULT_CONSENSUS_CONFIDENCE,
    DebateResult,
    DebateRound,
    DebateStrategy,
    DispatchFn,
)
from .strategy_support import _StrategySupportMixin


class _StrategiesMixin(_StrategySupportMixin):
    """Estrategias de debate usadas por DebateOrchestrator."""
    def _execute_consensus(
        self,
        task: str,
        agents: list[str],
        max_rounds: int,
        dispatch_fn: DispatchFn,
        session_id: str,
    ) -> DebateResult:
        """All agents produce answers independently, then vote (conference)."""
        rounds: list[DebateRound] = []
        all_outputs: dict[str, str] = {}

        # --- Round 1: Independent answers ---
        round1 = DebateRound(round_num=1)
        for agent in agents:
            context = {
                "strategy": DebateStrategy.CONSENSUS.value,
                "round": 1,
                "previous_outputs": dict(all_outputs),
                "feedback": {},
                "phase": "independent_answer",
            }
            output = dispatch_fn(agent, task, context)
            round1.agent_outputs[agent] = output
            all_outputs[agent] = output

            # Log via AgentBus
            self._log_agent_message(session_id, agent, task, output, round_num=1)

        # Round 1 confidence: how much do initial answers agree?
        round1.confidence = self._compute_agreement(round1.agent_outputs)
        round1.synthesis = self._synthesize_answers(round1.agent_outputs)
        rounds.append(round1)

        # --- Round 2 (if max_rounds > 1): Conference / Voting ---
        if max_rounds >= 2:
            round2 = DebateRound(round_num=2)

            # Each agent reviews all other answers
            for agent in agents:
                other_outputs = {
                    a: out for a, out in all_outputs.items() if a != agent
                }
                conference_context = {
                    "strategy": DebateStrategy.CONSENSUS.value,
                    "round": 2,
                    "previous_outputs": dict(all_outputs),
                    "feedback": {},
                    "phase": "conference_vote",
                    "other_answers": other_outputs,
                }
                vote = dispatch_fn(agent, task, conference_context)
                round2.critique_feedback[agent] = vote

            # Determine winner by similarity clustering
            winner_output, winner_agreement = self._majority_winner(all_outputs)

            round2.synthesis = (
                f"Consenso tras conferencia: {winner_output[:200]}"
            )
            round2.confidence = winner_agreement
            rounds.append(round2)

        else:
            # Single round — pick best by agreement directly
            winner_output, winner_agreement = self._majority_winner(all_outputs)

        # Determine final answer
        if max_rounds >= 2:
            final_answer = rounds[-1].synthesis
        else:
            final_answer = winner_output

        # Overall confidence: average of round confidences
        overall_confidence = (
            sum(r.confidence for r in rounds) / len(rounds) if rounds else 0.0
        )

        # Agent agreement: how aligned were agents in the final round
        final_agreement = rounds[-1].confidence if rounds else 0.0

        return DebateResult(
            session_id=session_id,
            task=task,
            strategy=DebateStrategy.CONSENSUS,
            rounds=rounds,
            final_answer=final_answer,
            confidence=overall_confidence,
            agent_agreement=final_agreement,
            metadata={
                "num_agents": len(agents),
                "num_rounds": len(rounds),
                "agents": list(agents),
                "strategy": DebateStrategy.CONSENSUS.value,
            },
        )

    async def _execute_consensus_async(
        self,
        task: str,
        agents: list[str],
        max_rounds: int,
        dispatch_fn: DispatchFn,
        session_id: str,
        convergence_threshold: float = CONVERGENCE_THRESHOLD,
        fallback_confidence: float = DEFAULT_CONSENSUS_CONFIDENCE,
    ) -> DebateResult:
        """Version asincrona de consenso: agentes responden en paralelo (PaCoRe)."""
        rounds = await self._run_consensus_rounds_async(
            task, agents, max_rounds, dispatch_fn, session_id,
            convergence_threshold,
        )
        overall_confidence = self._average_round_confidence(
            rounds, fallback_confidence
        )
        return self._build_async_consensus_result(
            task, agents, session_id, rounds, overall_confidence,
            convergence_threshold,
        )

    async def _run_async_dispatch(
        self,
        agent: str,
        task: str,
        dispatch_fn: DispatchFn,
        context: dict[str, Any],
    ) -> str:
        """
        Ejecutar dispatch de un agente de forma asincrona (en un thread).

        WHY: ``dispatch_fn`` suele ser I/O-bound (invocacion LLM) y de firma
        sincrona ``(agent, task, context)``; se ejecuta en el executor por
        defecto para no bloquear el event loop. El ``context`` es obligatorio
        por contrato de ``DispatchFn``.

        Args:
            agent: Nombre del agente.
            task: Tarea a ejecutar.
            dispatch_fn: Funcion de dispatch ``(agent, task, context) -> str``.
            context: Contexto de la ronda (strategy/round/phase/...).

        Returns:
            Respuesta del agente.
        """
        import asyncio

        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, dispatch_fn, agent, task, context)

    def _execute_critique(
        self,
        task: str,
        agents: list[str],
        max_rounds: int,
        dispatch_fn: DispatchFn,
        session_id: str,
    ) -> DebateResult:
        """Primary agent produces an answer, secondary agent critiques, then refinement."""
        rounds: list[DebateRound] = []
        primary, critic, refiners = self._critique_roles(agents)
        round1, primary_output = self._run_critique_round1(
            task, primary, dispatch_fn, session_id
        )
        rounds.append(round1)
        outputs_so_far = {primary: primary_output}
        feedback_so_far: dict[str, str] = {}
        extra, has_refinement = self._run_critique_extra_rounds(
            task, max_rounds, critic, primary, refiners, primary_output,
            outputs_so_far, feedback_so_far, dispatch_fn, session_id,
        )
        rounds.extend(extra)
        final_answer = self._critique_final_answer(
            rounds, primary_output, has_refinement
        )
        overall = self._average_round_confidence(rounds, 0.0)
        return self._build_critique_result(
            task, agents, session_id, rounds, primary, critic,
            final_answer, overall,
        )

    def _execute_deliberation(
        self,
        task: str,
        agents: list[str],
        max_rounds: int,
        dispatch_fn: DispatchFn,
        session_id: str,
    ) -> DebateResult:
        """Sequential debate where each agent builds on the previous output."""
        rounds: list[DebateRound] = []
        outputs_so_far: dict[str, str] = {}
        num_agents = len(agents)

        for i, agent in enumerate(agents):
            if i >= max_rounds:
                break

            round_i = DebateRound(round_num=i + 1)
            context = {
                "strategy": DebateStrategy.DELIBERATION.value,
                "round": i + 1,
                "previous_outputs": dict(outputs_so_far),
                "feedback": {},
                "phase": "deliberation",
                "agent_index": i,
                "total_agents": num_agents,
            }

            output = dispatch_fn(agent, task, context)
            round_i.agent_outputs[agent] = output
            outputs_so_far[agent] = output
            self._log_agent_message(session_id, agent, task, output, round_num=i + 1, phase="deliberation")

            # Confidence increases as more agents contribute
            progress = (i + 1) / num_agents
            round_i.confidence = 0.3 + (progress * 0.5)
            round_i.synthesis = output

            rounds.append(round_i)

        # Final round's output is the synthesized answer
        final_round = rounds[-1] if rounds else DebateRound(round_num=0)
        final_answer = final_round.synthesis or (
            next(iter(final_round.agent_outputs.values()))
            if final_round.agent_outputs else ""
        )

        overall_confidence = (
            sum(r.confidence for r in rounds) / len(rounds) if rounds else 0.0
        )

        # Agreement: how consistent were the outputs across rounds
        texts = [r.synthesis or next(iter(r.agent_outputs.values()), "") for r in rounds]
        pairwise_similarities = []
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                pairwise_similarities.append(
                    self._text_similarity(texts[i], texts[j])
                )
        agreement = (
            sum(pairwise_similarities) / len(pairwise_similarities)
            if pairwise_similarities else 0.0
        )

        return DebateResult(
            session_id=session_id,
            task=task,
            strategy=DebateStrategy.DELIBERATION,
            rounds=rounds,
            final_answer=final_answer,
            confidence=overall_confidence,
            agent_agreement=agreement,
            metadata={
                "num_agents": len(agents),
                "num_rounds": len(rounds),
                "agents": list(agents),
                "strategy": DebateStrategy.DELIBERATION.value,
            },
        )
