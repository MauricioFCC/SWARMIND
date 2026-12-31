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

import json
from enum import Enum
from typing import Any

import pytest

from harness.orchestrator.debate_orchestrator import (
    DebateOrchestrator,
    DebateResult,
    DebateRound,
    DebateStrategy,
    DispatchFn,
)
from harness.orchestrator.task_orchestrator import TaskOrchestrator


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

class TestDebateStrategy:
    """Verify the DebateStrategy enum."""

    def test_strategy_values(self):
        assert DebateStrategy.CONSENSUS.value == "consensus"
        assert DebateStrategy.CRITIQUE.value == "critique"
        assert DebateStrategy.DELIBERATION.value == "deliberation"

    def test_strategy_members(self):
        names = {m.name for m in DebateStrategy}
        assert names == {"CONSENSUS", "CRITIQUE", "DELIBERATION"}

    def test_strategy_from_string(self):
        assert DebateStrategy("consensus") == DebateStrategy.CONSENSUS
        assert DebateStrategy("critique") == DebateStrategy.CRITIQUE
        assert DebateStrategy("deliberation") == DebateStrategy.DELIBERATION

    def test_strategy_is_enum(self):
        assert issubclass(DebateStrategy, str)
        assert issubclass(DebateStrategy, Enum)

class TestDebateRound:
    """Verify the DebateRound dataclass."""

    def test_default_creation(self):
        r = DebateRound(round_num=1)
        assert r.round_num == 1
        assert r.agent_outputs == {}
        assert r.critique_feedback == {}
        assert r.synthesis == ""
        assert r.confidence == 0.0

    def test_to_dict(self):
        r = DebateRound(
            round_num=2,
            agent_outputs={"builder": "code", "scientist": "research"},
            critique_feedback={"guardian": "needs tests"},
            synthesis="final output",
            confidence=0.85,
        )
        d = r.to_dict()
        assert d["round_num"] == 2
        assert d["agent_outputs"]["builder"] == "code"
        assert d["critique_feedback"]["guardian"] == "needs tests"
        assert d["synthesis"] == "final output"
        assert d["confidence"] == 0.85

class TestDebateResult:
    """Verify the DebateResult dataclass and serialization."""

    def test_default_creation(self):
        result = DebateResult(
            session_id="test-123",
            task="Design API",
            strategy=DebateStrategy.CONSENSUS,
        )
        assert result.session_id == "test-123"
        assert result.task == "Design API"
        assert result.strategy == DebateStrategy.CONSENSUS
        assert result.rounds == []
        assert result.final_answer == ""
        assert result.confidence == 0.0
        assert result.agent_agreement == 0.0

    def test_serialization(self):
        result = DebateResult(
            session_id="ser-test",
            task="Test task",
            strategy=DebateStrategy.CRITIQUE,
            rounds=[
                DebateRound(round_num=1, agent_outputs={"a1": "out1"}, confidence=0.5),
            ],
            final_answer="out1",
            confidence=0.5,
            agent_agreement=0.8,
            metadata={"agents": ["a1", "a2"]},
        )
        d = result.to_dict()
        assert d["session_id"] == "ser-test"
        assert d["strategy"] == "critique"
        assert len(d["rounds"]) == 1
        assert d["final_answer"] == "out1"
        assert d["confidence"] == 0.5
        assert d["agent_agreement"] == 0.8
        assert d["metadata"]["agents"] == ["a1", "a2"]

    def test_round_metadata_in_result(self):
        """DebateRound metadata is preserved in the result's round list."""
        r1 = DebateRound(
            round_num=1,
            agent_outputs={"builder": "answer A", "scientist": "answer B"},
            critique_feedback={},
            synthesis="",
            confidence=0.6,
        )
        result = DebateResult(
            session_id="meta-test",
            task="Meta test",
            strategy=DebateStrategy.CONSENSUS,
            rounds=[r1],
            final_answer="answer A",
            confidence=0.6,
            agent_agreement=0.5,
            metadata={"num_agents": 2, "agents": ["builder", "scientist"]},
        )
        assert result.metadata["num_agents"] == 2
        assert result.rounds[0].confidence == 0.6
        assert result.rounds[0].agent_outputs["builder"] == "answer A"

    def test_json_serializable(self):
        """Result dict should be JSON-serializable."""
        result = DebateResult(
            session_id="json-test",
            task="JSON test",
            strategy=DebateStrategy.DELIBERATION,
            rounds=[
                DebateRound(round_num=1, agent_outputs={"a": "x"}, confidence=0.9),
            ],
            final_answer="x",
            confidence=0.9,
            agent_agreement=1.0,
        )
        json_str = json.dumps(result.to_dict())
        parsed = json.loads(json_str)
        assert parsed["session_id"] == "json-test"
        assert parsed["strategy"] == "deliberation"
        assert len(parsed["rounds"]) == 1

class TestConsensusStrategy:
    """Verify the CONSENSUS debate strategy."""

    def test_consensus_basic(self, orchestrator, mock_dispatch):
        """All agents produce answers, then vote."""
        result = orchestrator.debate(
            task="Design API architecture",
            agents=["builder", "scientist", "guardian"],
            strategy=DebateStrategy.CONSENSUS,
            dispatch_fn=mock_dispatch,
        )
        assert result.strategy == DebateStrategy.CONSENSUS
        assert len(result.rounds) >= 1
        assert len(result.final_answer) > 0
        assert result.confidence >= 0.0
        assert result.agent_agreement >= 0.0

    def test_consensus_with_2_agents(self, orchestrator, mock_dispatch):
        """Consensus works with only 2 agents."""
        result = orchestrator.debate(
            task="Evaluate tech stack",
            agents=["builder", "scientist"],
            strategy=DebateStrategy.CONSENSUS,
            dispatch_fn=mock_dispatch,
        )
        assert len(result.rounds) >= 1
        assert result.metadata["num_agents"] == 2
        assert result.final_answer != ""

    def test_consensus_with_3_agents(self, orchestrator, mock_dispatch):
        """Consensus works with 3 agents (standard case)."""
        result = orchestrator.debate(
            task="Design system architecture",
            agents=["builder", "scientist", "guardian"],
            strategy=DebateStrategy.CONSENSUS,
            dispatch_fn=mock_dispatch,
        )
        assert result.metadata["num_agents"] == 3
        assert len(result.rounds) >= 1
        assert result.final_answer != ""

    def test_consensus_confidence_high(self, orchestrator):
        """When agents agree closely, confidence should be high."""
        def agreeing_dispatch(agent, task, context):
            return "Usar Rust con Axum para la API."

        result = orchestrator.debate(
            task="Pick framework",
            agents=["builder", "scientist", "guardian"],
            strategy=DebateStrategy.CONSENSUS,
            max_rounds=1,
            dispatch_fn=agreeing_dispatch,
        )
        # All agents said the same thing → high agreement
        assert result.agent_agreement >= 0.9
        assert result.confidence >= 0.9

    def test_consensus_confidence_low(self, orchestrator):
        """When agents disagree, confidence should be low."""
        def disagreeing_dispatch(agent, task, context):
            responses = {
                "builder": "Usar Rust con Axum.",
                "scientist": "Usar Go con Gin.",
                "guardian": "Usar Python con FastAPI.",
            }
            return responses.get(agent, "Opción neutral.")

        result = orchestrator.debate(
            task="Pick framework",
            agents=["builder", "scientist", "guardian"],
            strategy=DebateStrategy.CONSENSUS,
            max_rounds=1,
            dispatch_fn=disagreeing_dispatch,
        )
        # All different → low agreement (< 0.3 threshold)
        assert result.agent_agreement < 0.5

    def test_consensus_max_rounds(self, orchestrator, mock_dispatch):
        """max_rounds=1 produces only 1 round (no conference phase)."""
        result = orchestrator.debate(
            task="Quick decision",
            agents=["builder", "guardian"],
            strategy=DebateStrategy.CONSENSUS,
            max_rounds=1,
            dispatch_fn=mock_dispatch,
        )
        assert len(result.rounds) == 1

    def test_consensus_max_rounds_2(self, orchestrator, mock_dispatch):
        """max_rounds=2 adds a conference/voting round."""
        result = orchestrator.debate(
            task="Decision with review",
            agents=["builder", "guardian"],
            strategy=DebateStrategy.CONSENSUS,
            max_rounds=2,
            dispatch_fn=mock_dispatch,
        )
        assert len(result.rounds) == 2

class TestCritiqueStrategy:
    """Verify the CRITIQUE debate strategy."""

    def test_critique_basic(self, orchestrator, mock_dispatch):
        """Primary agent answers, secondary critiques."""
        result = orchestrator.debate(
            task="Design authentication system",
            agents=["builder", "guardian"],
            strategy=DebateStrategy.CRITIQUE,
            dispatch_fn=mock_dispatch,
        )
        assert result.strategy == DebateStrategy.CRITIQUE
        assert len(result.rounds) >= 2
        assert result.final_answer != ""

    def test_critique_with_2_agents(self, orchestrator, mock_dispatch):
        """Critique works with exactly 2 agents (primary + critic)."""
        result = orchestrator.debate(
            task="Review architecture proposal",
            agents=["builder", "guardian"],
            strategy=DebateStrategy.CRITIQUE,
            max_rounds=2,
            dispatch_fn=mock_dispatch,
        )
        assert result.metadata["num_agents"] == 2
        assert result.metadata["primary_agent"] == "builder"
        assert result.metadata["critic_agent"] == "guardian"

    def test_critique_refinement(self, orchestrator, mock_dispatch):
        """With max_rounds=3, primary agent refines after critique."""
        result = orchestrator.debate(
            task="Design DB schema",
            agents=["builder", "guardian"],
            strategy=DebateStrategy.CRITIQUE,
            max_rounds=3,
            dispatch_fn=mock_dispatch,
        )
        assert len(result.rounds) == 3
