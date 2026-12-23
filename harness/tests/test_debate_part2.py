"""
Tests for DebateOrchestrator — multi-agent debate with consolidation strategies.

Verifies:
  - Three strategy implementations (CONSENSUS, CRITIQUE, DELIBERATION)
  - Data structures (DebateRound, DebateResult, DebateStrategy enum)
  - Integration with TaskPlanner (debate template)
  - Integration with TaskOrchestrator (debate routing)
  - Edge cases (empty task, 2 agents, 3 agents, confidence)
"""

from __future__ import annotations

from typing import Any

import pytest

from harness.orchestrator.debate_orchestrator import (
    DebateOrchestrator,
    DebateResult,
    DebateStrategy,
    DispatchFn,
)
from harness.orchestrator.task_orchestrator import TaskOrchestrator
from harness.orchestrator.task_planner import (
    SUBTASK_TEMPLATES,
    TaskPlanner,
)


@pytest.fixture
def orchestrator():
    """DebateOrchestrator instance without vector store (memory-only)."""
    return DebateOrchestrator(vector_store=None)

@pytest.fixture
def mock_dispatch() -> DispatchFn:
    """Factory that returns a deterministic dispatch function."""
    def _dispatch(agent: str, task: str, context: dict[str, Any]) -> str:
        responses = {
            "builder": (
                "Propongo implementar usando Rust con Axum. "
                "La arquitectura debe ser modular con endpoints REST claros."
            ),
            "scientist": (
                "Recomiendo evaluar opciones: Rust vs Go. "
                "Estudios muestran que Rust tiene mejor rendimiento en I/O."
            ),
            "guardian": (
                "Debemos asegurar calidad con tests unitarios, "
                "seguridad OWASP y documentación completa."
            ),
            "coordinator": (
                "Síntesis: usar Rust con Axum, con tests y documentación. "
                "La decisión final considera todas las perspectivas."
            ),
        }
        return responses.get(
            agent,
            f"[{agent}] Análisis para: {task[:60]}...",
        )
    return _dispatch

@pytest.fixture
def task_orch():
    """TaskOrchestrator instance (memory-only)."""
    return TaskOrchestrator()

class TestDeliberationStrategy:
    """Verify the DELIBERATION debate strategy."""

    def test_deliberation_basic(self, orchestrator, mock_dispatch):
        """Sequential debate where each agent builds on previous."""
        result = orchestrator.debate(
            task="Design system architecture",
            agents=["builder", "scientist", "coordinator"],
            strategy=DebateStrategy.DELIBERATION,
            dispatch_fn=mock_dispatch,
        )
        assert result.strategy == DebateStrategy.DELIBERATION
        assert len(result.rounds) >= 2
        assert result.final_answer != ""

    def test_deliberation_with_3_agents(self, orchestrator, mock_dispatch):
        """Deliberation with 3 agents produces 3 rounds."""
        result = orchestrator.debate(
            task="Design deployment pipeline",
            agents=["builder", "scientist", "guardian"],
            strategy=DebateStrategy.DELIBERATION,
            max_rounds=3,
            dispatch_fn=mock_dispatch,
        )
        assert result.metadata["num_agents"] == 3
        assert len(result.rounds) == 3
        # Each round should have a different agent's output
        agents_in_rounds = set()
        for r in result.rounds:
            agents_in_rounds.update(r.agent_outputs.keys())
        assert len(agents_in_rounds) == 3

class TestDebateEdgeCases:
    """Verify edge case handling."""

    def test_empty_task_raises(self, orchestrator, mock_dispatch):
        """Empty task should raise ValueError."""
        with pytest.raises(ValueError, match="cannot be empty"):
            orchestrator.debate(
                task="",
                agents=["builder", "guardian"],
                dispatch_fn=mock_dispatch,
            )

    def test_single_agent_raises(self, orchestrator, mock_dispatch):
        """Single agent should raise ValueError (need at least 2)."""
        with pytest.raises(ValueError, match="at least 2 agents"):
            orchestrator.debate(
                task="Design API",
                agents=["builder"],
                dispatch_fn=mock_dispatch,
            )

    def test_default_dispatch_works(self, orchestrator):
        """Without dispatch_fn, the default fallback should work."""
        result = orchestrator.debate(
            task="Evaluate options",
            agents=["builder", "scientist"],
            strategy=DebateStrategy.CONSENSUS,
            max_rounds=1,
        )
        assert result.final_answer != ""
        assert result.confidence >= 0.0

    def test_strategy_enum_value(self):
        """All strategy enum values are valid strings."""
        assert DebateStrategy.CONSENSUS in DebateStrategy
        assert DebateStrategy.CRITIQUE in DebateStrategy
        assert DebateStrategy.DELIBERATION in DebateStrategy

class TestConsolidate:
    """Verify the consolidate() helper."""

    def test_consolidate_returns_final_answer(self, orchestrator, mock_dispatch):
        """consolidate() should return the final_answer from the result."""
        result = orchestrator.debate(
            task="Design API",
            agents=["builder", "guardian"],
            strategy=DebateStrategy.CONSENSUS,
            max_rounds=1,
            dispatch_fn=mock_dispatch,
        )
        consolidated = orchestrator.consolidate(result)
        assert consolidated == result.final_answer
        assert len(consolidated) > 0

    def test_consolidate_empty_result(self, orchestrator):
        """consolidate() on an empty result returns empty string."""
        result = DebateResult(
            session_id="empty",
            task="",
            strategy=DebateStrategy.CONSENSUS,
        )
        assert orchestrator.consolidate(result) == ""

class TestDebateTemplateInPlanner:
    """Verify the debate template exists and works in TaskPlanner."""

    def test_debate_template_exists(self):
        """SUBTASK_TEMPLATES should contain a 'debate' entry."""
        assert "debate" in SUBTASK_TEMPLATES

    def test_debate_template_structure(self):
        """Debate template should have proper structure."""
        tpl = SUBTASK_TEMPLATES["debate"]
        assert "triggers" in tpl
        assert "description" in tpl
        assert "subtasks" in tpl
        assert len(tpl["subtasks"]) >= 4

    def test_debate_template_triggers(self):
        """Debate template triggers should include debate keywords."""
        tpl = SUBTASK_TEMPLATES["debate"]
        triggers = tpl["triggers"]
        assert "debate" in triggers
        assert "discutir" in triggers
        assert "consenso" in triggers
        assert "votar" in triggers
        assert "criticar" in triggers
        assert "revisar" in triggers

    def test_debate_template_subtask_agents(self):
        """Debate subtasks should involve coordinator, builder, scientist, guardian."""
        tpl = SUBTASK_TEMPLATES["debate"]
        agents = {s["agent"] for s in tpl["subtasks"]}
        assert "coordinator" in agents
        assert "builder" in agents
        assert "scientist" in agents
        assert "guardian" in agents

    def test_debate_template_detected_by_keyword(self):
        """TaskPlanner should detect 'debate' keyword and use debate template."""
        planner = TaskPlanner()
        # Use a message that ONLY matches the debate template (no other template triggers)
        plan = planner.decompose("debate para decidir el mejor enfoque tecnico")
        assert plan.template_name == "debate"

    def test_debate_template_detected_by_votar(self):
        """TaskPlanner should detect 'votar' keyword -> debate template."""
        planner = TaskPlanner()
        plan = planner.decompose("votar entre opciones de diseño de base de datos")
        assert plan.template_name == "debate"

    def test_debate_template_detected_by_revisar(self):
        """TaskPlanner should detect 'revisar' keyword -> debate template."""
        planner = TaskPlanner()
        plan = planner.decompose("revisar y discutir el enfoque de arquitectura")
        assert plan.template_name == "debate"

    def test_debate_plan_has_coordinator_first(self):
        """Debate plan's first subtask should be coordinator."""
        planner = TaskPlanner()
        plan = planner.decompose("debate para decidir el mejor camino")
        assert plan.subtasks[0].agent == "coordinator"

    def test_debate_plan_has_correct_subtasks(self):
        """Debate plan should have 5 subtasks with proper dependencies."""
        planner = TaskPlanner()
        plan = planner.decompose("debate sobre elección de framework")
        assert len(plan.subtasks) == 5
        # Level 0: coordinator (facilitate)
        # Level 1: builder, scientist, guardian (parallel)
        # Level 2: coordinator (consolidate)
        levels = plan.get_levels()
        assert len(levels) == 3
        assert levels[0][0].agent == "coordinator"
        assert {s.agent for s in levels[1]} == {"builder", "scientist", "guardian"}
        assert levels[2][0].agent == "coordinator"

    def test_debate_template_not_detected_for_normal_tasks(self):
        """Normal tasks should not use the debate template."""
        planner = TaskPlanner()
        plan = planner.decompose("implementa una API REST en Rust")
        assert plan.template_name != "debate"

class TestDebateOrchestratorIntegration:
    """Verify integration between TaskOrchestrator and DebateOrchestrator."""

    @pytest.mark.asyncio
    async def test_orchestrator_detects_debate(self, task_orch):
        """TaskOrchestrator should detect debate plan and set is_debate=True."""
        result = await task_orch.process_message("debate sobre arquitectura del sistema")
        assert result.is_debate is True
        # Should have debate_agents populated
        assert len(result.debate_agents) >= 2

    @pytest.mark.asyncio
    async def test_orchestrator_debate_agents(self, task_orch):
        """Debate plan should extract non-coordinator agents."""
        result = await task_orch.process_message("debate sobre elección de stack tecnológico")
        assert len(result.debate_agents) >= 2
        assert "coordinator" not in result.debate_agents

    @pytest.mark.asyncio
    async def test_orchestrator_no_debate_for_normal(self, task_orch):
        """Normal (non-debate) tasks should have is_debate=False."""
        result = await task_orch.process_message("implementa una API REST")
        assert result.is_debate is False

    @pytest.mark.asyncio
    async def test_orchestrator_debate_strategy_default(self, task_orch):
        """Debate plan should default to 'consensus' strategy."""
        result = await task_orch.process_message("debate sobre diseño de base de datos")
        assert result.debate_strategy == "consensus"

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_orchestrator_run_debate(self, task_orch):
        """run_debate() should produce a valid DebateResult."""
        result = await task_orch.process_message("debate sobre arquitectura de microservicios")
        debate_result = await task_orch.run_debate(
            session_id=result.session_id,
            task=result.original_message,
            agents=["builder", "scientist", "guardian"],
        )
        assert debate_result is not None
        assert isinstance(debate_result, DebateResult)
        assert debate_result.final_answer != ""
        assert debate_result.confidence >= 0.0

    @pytest.mark.asyncio
    async def test_orchestrator_run_debate_with_mock(self, task_orch, mock_dispatch):
        """run_debate() with custom dispatch function."""
        result = await task_orch.process_message("debate sobre estrategia de testing")
        debate_result = await task_orch.run_debate(
            session_id=result.session_id,
            task=result.original_message,
            agents=["builder", "guardian"],
            strategy="consensus",
            dispatch_fn=mock_dispatch,
        )
        assert debate_result.strategy == DebateStrategy.CONSENSUS
        assert debate_result.final_answer != ""

    @pytest.mark.asyncio
    async def test_orchestrator_run_debate_critique(self, task_orch, mock_dispatch):
        """run_debate() with critique strategy."""
        result = await task_orch.process_message("debate sobre seguridad")
        debate_result = await task_orch.run_debate(
            session_id=result.session_id,
            task=result.original_message,
            agents=["builder", "guardian"],
            strategy="critique",
            dispatch_fn=mock_dispatch,
        )
        assert debate_result.strategy == DebateStrategy.CRITIQUE

    @pytest.mark.asyncio
    async def test_orchestrator_run_debate_deliberation(self, task_orch, mock_dispatch):
        """run_debate() with deliberation strategy."""
        result = await task_orch.process_message("debate sobre diseño de API")
        debate_result = await task_orch.run_debate(
            session_id=result.session_id,
            task=result.original_message,
            agents=["builder", "scientist", "guardian"],
            strategy="deliberation",
            dispatch_fn=mock_dispatch,
        )
        assert debate_result.strategy == DebateStrategy.DELIBERATION

    @pytest.mark.asyncio
    @pytest.mark.slow
    async def test_orchestrator_debate_result_has_rounds(self, task_orch, mock_dispatch):
        """Debate result from orchestrator should contain rounds."""
        result = await task_orch.process_message("debate sobre optimización de queries")
        debate_result = await task_orch.run_debate(
            session_id=result.session_id,
            task=result.original_message,
            agents=["builder", "scientist"],
            strategy="consensus",
            dispatch_fn=mock_dispatch,
        )
        assert len(debate_result.rounds) > 0
        # Each round should have agent outputs OR critique feedback
        for round_data in debate_result.rounds:
            has_outputs = len(round_data.agent_outputs) > 0
            has_feedback = len(round_data.critique_feedback) > 0
            assert has_outputs or has_feedback, (
                f"Round {round_data.round_num} has no outputs or feedback"
            )

    @pytest.mark.asyncio
    async def test_orchestrator_target_agent_for_debate(self, task_orch):
        """Debate plan should target coordinator (since level 0 is coordinator)."""
        result = await task_orch.process_message("debate sobre estrategia")
        assert result.target_agent == "coordinator"
