"""
Tests para AdaptivePlanner — meta-agente que ajusta topología del plan
basado en feedback de ejecuciones anteriores e integración PSMAS.

Cubre: inicialización, selección de estrategia, adaptación por feedback,
re-planificación, phase scheduling PSMAS, compresión de contexto,
persistencia y edge cases.
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from harness.orchestrator.adaptive_planner import (
    ALWAYS_ACTIVE_AGENTS,
    AdaptivePlanner,
    PhasePlan,
    PlanFeedback,
    PlanStrategy,
    StrategyStats,
)


@pytest.fixture
def planner():
    """AdaptivePlanner sin persistencia."""
    return AdaptivePlanner()

@pytest.fixture
def planner_with_storage(tmp_path):
    """AdaptivePlanner con ruta de persistencia temporal."""
    storage = tmp_path / "adaptive_planner_stats.json"
    return AdaptivePlanner(storage_path=str(storage))

@pytest.fixture
def sample_feedback() -> PlanFeedback:
    """Feedback sample para pruebas."""
    return PlanFeedback(
        session_id="sess_001",
        task_hash="abc123",
        task_type="implement",
        strategy_used=PlanStrategy.HYBRID,
        subtask_count=5,
        level_count=3,
        success_count=4,
        failure_count=1,
        total_duration_ms=1500.0,
        success_rate=0.8,
    )

@pytest.fixture
def sample_feedback_low_rate() -> PlanFeedback:
    """Feedback con baja tasa de éxito (para trigger de re-plan)."""
    return PlanFeedback(
        session_id="sess_002",
        task_hash="def456",
        task_type="deploy",
        strategy_used=PlanStrategy.SEQUENTIAL,
        subtask_count=4,
        level_count=2,
        success_count=1,
        failure_count=3,
        total_duration_ms=3000.0,
        success_rate=0.25,
    )

class TestDataclasses:
    """Tests para PlanFeedback, StrategyStats y PhasePlan."""

    def test_plan_feedback_to_dict(self, sample_feedback):
        """PlanFeedback.to_dict() debe incluir todos los campos clave."""
        d = sample_feedback.to_dict()
        assert d["session_id"] == "sess_001"
        assert d["strategy_used"] == "hybrid"
        assert d["success_rate"] == 0.8
        assert "timestamp" in d

    def test_strategy_stats_success_rate(self):
        """StrategyStats.success_rate debe calcularse correctamente."""
        stats = StrategyStats(strategy=PlanStrategy.SINGLE_AGENT)
        stats.total_uses = 10
        stats.total_successes = 7
        assert stats.success_rate == 0.7

    def test_strategy_stats_success_rate_zero_uses(self):
        """Con 0 usos, success_rate debe ser 0.0."""
        stats = StrategyStats(strategy=PlanStrategy.HYBRID)
        assert stats.success_rate == 0.0

    def test_strategy_stats_update(self, sample_feedback):
        """StrategyStats.update() debe actualizar promedios."""
        stats = StrategyStats(strategy=PlanStrategy.HYBRID)
        stats.update(sample_feedback)
        assert stats.total_uses == 1
        assert stats.total_successes == 1
        assert stats.avg_duration_ms == 1500.0

    def test_strategy_stats_update_with_failure(self):
        """Feedback con success_rate < 0.7 debe contar como fallo."""
        stats = StrategyStats(strategy=PlanStrategy.SINGLE_AGENT)
        fail_fb = PlanFeedback(
            session_id="s", task_hash="h", task_type="t",
            strategy_used=PlanStrategy.SINGLE_AGENT,
            subtask_count=1, level_count=1,
            success_count=0, failure_count=1,
            total_duration_ms=100.0, success_rate=0.0,
        )
        stats.update(fail_fb)
        assert stats.total_failures == 1

    def test_phase_plan_to_dict(self):
        """PhasePlan.to_dict() debe incluir agent_phases y task_type."""
        pp = PhasePlan(
            agent_phases={"builder": 0.0, "scientist": 120.0},
            task_type="implement",
        )
        d = pp.to_dict()
        assert d["agent_phases"]["builder"] == 0.0
        assert d["task_type"] == "implement"
        assert "created_at" in d

class TestInitialization:
    """Tests de inicialización del AdaptivePlanner."""

    def test_init_defaults(self, planner):
        """Inicialización con valores por defecto."""
        assert planner._min_samples == 3
        assert len(planner._strategy_stats) == 4
        assert planner._feedback_history == []
        assert planner._best_strategies == {}

    def test_init_with_storage_path(self, tmp_path):
        """Inicialización con storage_path debe persistir."""
        storage = tmp_path / "test_stats.json"
        planner = AdaptivePlanner(storage_path=str(storage))
        assert planner._storage_path == str(storage)

    def test_init_strategies_all_present(self, planner):
        """Todos los PlanStrategy deben estar en _strategy_stats."""
        for s in PlanStrategy:
            assert s.value in planner._strategy_stats

    @patch("harness.orchestrator.adaptive_planner.AdaptivePlanner._load")
    def test_init_loads_persistence(self, mock_load, tmp_path):
        """Si hay storage_path, debe cargar datos al iniciar."""
        storage = tmp_path / "stats.json"
        AdaptivePlanner(storage_path=str(storage))
        mock_load.assert_called_once()

class TestChooseStrategy:
    """Tests para la selección de estrategia."""

    def test_choose_known_strategy(self, planner):
        """Si se pasa known_strategy, debe usarlo directamente."""
        result = planner.choose_strategy(
            "test", known_strategy=PlanStrategy.SINGLE_AGENT,
        )
        assert result == PlanStrategy.SINGLE_AGENT

    def test_choose_force_agent_single(self, planner):
        """Si hay force_agent, debe retornar SINGLE_AGENT."""
        result = planner.choose_strategy(
            "test", force_agent="software-engineer",
        )
        assert result == PlanStrategy.SINGLE_AGENT

    def test_choose_by_task_type_implement(self, planner):
        """Tarea 'implement' debe seleccionar HYBRID."""
        result = planner.choose_strategy("implementar API REST con Docker")
        assert result == PlanStrategy.HYBRID

    def test_choose_by_task_type_research(self, planner):
        """Tarea 'research' debe seleccionar SINGLE_AGENT."""
        result = planner.choose_strategy("investigar arquitectura")
        assert result == PlanStrategy.SINGLE_AGENT

    def test_choose_by_task_type_deploy(self, planner):
        """Tarea 'deploy' debe seleccionar SEQUENTIAL."""
        result = planner.choose_strategy("deploy a producción")
        assert result == PlanStrategy.SEQUENTIAL

    def test_choose_best_known_strategy(self, planner):
        """Si hay mejor estrategia conocida con confianza > 0.7, debe usarla."""
        planner._best_strategies["type:implement"] = (
            PlanStrategy.FAN_OUT_FAN_IN, 0.85,
        )
        result = planner.choose_strategy(
            "implementar API", task_type="implement",
        )
        assert result == PlanStrategy.FAN_OUT_FAN_IN

    def test_choose_with_agents_phase_scheduling(self, planner):
        """Con 3+ agentes debe activar phase scheduling."""
        planner.choose_strategy(
            "investigar", agents=["builder", "scientist", "guardian"],
        )
        assert planner._phase_plan.agent_phases != {}

class TestPhaseScheduling:
    """Tests para phase scheduling PSMAS."""

    def test_assign_agent_phases_builder(self, planner):
        """Builder siempre debe tener fase 0."""
        phases = planner._assign_agent_phases(["builder"], "test")
        assert phases["builder"] == 0.0

    def test_assign_agent_phases_scientist(self, planner):
        """Scientist debe tener fase 120."""
        phases = planner._assign_agent_phases(["scientist"], "test")
        assert phases["scientist"] == 120.0

    def test_assign_agent_phases_guardian(self, planner):
        """Guardian debe tener fase 240."""
        phases = planner._assign_agent_phases(["guardian"], "test")
        assert phases["guardian"] == 240.0

    def test_assign_phases_all_always_active(self, planner):
        """Todos los ALWAYS_ACTIVE_AGENTS deben tener fase 0."""
        agents = list(ALWAYS_ACTIVE_AGENTS)
        phases = planner._assign_agent_phases(agents, "test")
        for a in agents:
            assert phases[a] == 0.0

    def test_get_phase_plan(self, planner):
        """get_phase_plan() debe retornar dict con agent_phases."""
        pp = planner.get_phase_plan()
        assert "agent_phases" in pp

    def test_get_active_agents_all_active_no_plan(self, planner):
        """Sin phase plan, todos los agentes deben estar activos."""
        active = planner.get_active_agents(
            ["builder", "scientist"], phase_degrees=0.0,
        )
        assert len(active) == 2

    def test_get_active_agents_with_plan(self, planner):
        """Con phase plan, solo agentes en ventana deben estar activos."""
        planner._phase_plan = PhasePlan(
            agent_phases={"builder": 0.0, "scientist": 120.0, "guardian": 240.0},
            task_type="test",
        )
        active = planner.get_active_agents(
            ["builder", "scientist", "guardian"], phase_degrees=0.0, window=60.0,
        )
        assert "builder" in active
        # scientist a 120° está fuera de la ventana de 60° alrededor de 0°
        assert "scientist" not in active

    def test_get_active_agents_fallback_closest(self, planner):
        """Si no hay activos, debe incluir el más cercano."""
        planner._phase_plan = PhasePlan(
            agent_phases={"scientist": 120.0, "guardian": 240.0},
            task_type="test",
        )
        active = planner.get_active_agents(
            ["scientist", "guardian"], phase_degrees=0.0, window=10.0,
        )
        assert len(active) >= 1

    def test_apply_phase_scheduling_less_than_3(self, planner):
        """Con menos de 3 agentes, phase plan debe estar vacío."""
        planner._apply_phase_scheduling(
            PlanStrategy.HYBRID, ["builder", "scientist"], "test",
        )
        assert planner._phase_plan.agent_phases == {}

    def test_apply_phase_scheduling_hybrid_with_3(self, planner):
        """HYBRID con 3+ agentes debe asignar phase plan."""
        planner._apply_phase_scheduling(
            PlanStrategy.HYBRID, ["builder", "scientist", "guardian"], "test",
        )
        assert len(planner._phase_plan.agent_phases) == 3

class TestContextCompression:
    """Tests para compress_context_for_idle."""

    def test_compress_short_context(self, planner):
        """Contexto corto debe retornarse sin cambios."""
        result = planner.compress_context_for_idle("agent", "Hola mundo", target_tokens=100)
        assert result == "Hola mundo"

    def test_compress_empty_context(self, planner):
        """Contexto vacío debe retornar ''."""
        result = planner.compress_context_for_idle("agent", "", target_tokens=100)
        assert result == ""

    def test_compress_essential_keywords(self, planner):
        """Debe mantener líneas con keywords esenciales y filtrar otras."""
        # Contexto lo suficientemente grande para evitar return early
        # pero con target_tokens alto para no truncar las líneas esenciales
        context = (
            "task: implementar API\n"
            + "otro texto sin keyword\n" * 50
            + "result: éxito\n"
        )
        # target_tokens=50 permite ~200 chars antes de truncar
        result = planner.compress_context_for_idle("agent", context, target_tokens=50)
        assert "task: implementar API" in result
        assert "result: éxito" in result
        assert "otro texto sin keyword" not in result

    def test_compress_truncation(self, planner):
        """Si excede target_tokens, debe truncar."""
        long_context = "task: " + "A" * 5000
        result = planner.compress_context_for_idle("agent", long_context, target_tokens=10)
        assert len(result) < len(long_context)
        assert "[...truncated" in result

    def test_compress_no_essential_fallback(self, planner):
        """Sin líneas esenciales, debe tomar primeras líneas."""
        context = "línea 1\nlínea 2\nlínea 3\nlínea 4"
        result = planner.compress_context_for_idle("agent", context, target_tokens=100)
        # Debe tener contenido (las primeras líneas significativas)
        assert result
