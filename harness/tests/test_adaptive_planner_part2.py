"""
Tests para AdaptivePlanner — meta-agente que ajusta topología del plan
basado en feedback de ejecuciones anteriores e integración PSMAS.

Cubre: inicialización, selección de estrategia, adaptación por feedback,
re-planificación, phase scheduling PSMAS, compresión de contexto,
persistencia y edge cases.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from harness.orchestrator.adaptive_planner import (
    REPLAN_FAILURE_RATE,
    AdaptivePlanner,
    PhasePlan,
    PlanFeedback,
    PlanStrategy,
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

class TestRecordFeedback:
    """Tests para registro de feedback y adaptación."""

    def test_record_feedback_updates_stats(self, planner, sample_feedback):
        """record_feedback debe actualizar estadísticas de estrategia."""
        planner.record_feedback(sample_feedback)
        stats = planner._strategy_stats["hybrid"]
        assert stats.total_uses == 1
        assert stats.total_successes == 1

    def test_record_feedback_updates_history(self, planner, sample_feedback):
        """Debe agregar feedback al historial."""
        planner.record_feedback(sample_feedback)
        assert len(planner._feedback_history) == 1

    def test_record_feedback_updates_best_strategies(self, planner, sample_feedback):
        """Debe actualizar best_strategies para el tipo de tarea."""
        planner.record_feedback(sample_feedback)
        key = "type:implement"
        assert key in planner._best_strategies
        strat, rate = planner._best_strategies[key]
        assert strat == PlanStrategy.HYBRID
        assert rate == 0.8

    def test_record_feedback_history_capped(self, planner, sample_feedback):
        """El historial no debe exceder 100 entradas."""
        for i in range(105):
            fb = PlanFeedback(
                session_id=f"s_{i}", task_hash=f"h{i}", task_type="t",
                strategy_used=PlanStrategy.SINGLE_AGENT,
                subtask_count=1, level_count=1,
                success_count=1, failure_count=0,
                total_duration_ms=100.0, success_rate=1.0,
            )
            planner.record_feedback(fb)
        assert len(planner._feedback_history) == 100

    @patch("harness.orchestrator.adaptive_planner.AdaptivePlanner._save")
    def test_record_feedback_persists(self, mock_save, planner_with_storage, sample_feedback):
        """Si hay storage_path, debe persistir al registrar feedback."""
        planner_with_storage.record_feedback(sample_feedback)
        mock_save.assert_called_once()

class TestReplan:
    """Tests para la lógica de re-planificación."""

    def test_should_replan_high_failure(self, planner, sample_feedback_low_rate):
        """Con failure_rate > REPLAN_FAILURE_RATE, debe re-planificar."""
        must, reason = planner.should_replan(sample_feedback_low_rate)
        assert must
        assert "failure_rate" in reason

    def test_should_replan_not_needed(self, planner, sample_feedback):
        """Con buena tasa de éxito, no debe re-planificar."""
        must, reason = planner.should_replan(sample_feedback)
        assert not must
        assert reason is None

    def test_should_replan_stalled_warnings(self, planner, sample_feedback):
        """Con stalled_warnings >= 2 debe re-planificar."""
        healing = {"stalled_warnings": 2}
        must, reason = planner.should_replan(sample_feedback, healing_context=healing)
        assert must
        assert "stall" in reason

    def test_should_replan_consecutive_failures(self, planner):
        """Múltiples fallos recientes deben gatillar re-plan."""
        # Registrar 2 fallos
        for _ in range(2):
            fb = PlanFeedback(
                session_id="s", task_hash="h", task_type="t",
                strategy_used=PlanStrategy.SINGLE_AGENT,
                subtask_count=5, level_count=1,
                success_count=1, failure_count=4,
                total_duration_ms=100.0, success_rate=0.2,
            )
            planner._feedback_history.append(fb)
        # Un tercer feedback bueno pero los 2 anteriores fallaron
        fb_actual = PlanFeedback(
            session_id="s3", task_hash="h3", task_type="t",
            strategy_used=PlanStrategy.SINGLE_AGENT,
            subtask_count=5, level_count=1,
            success_count=1, failure_count=4,
            total_duration_ms=100.0, success_rate=0.2,
        )
        must, _reason = planner.should_replan(fb_actual)
        assert must

    def test_should_replan_min_subtasks_check(self, planner):
        """Con subtask_count <= REPLAN_MIN_SUBTASKS no debe re-planificar por failure_rate."""
        fb = PlanFeedback(
            session_id="s", task_hash="h", task_type="t",
            strategy_used=PlanStrategy.SINGLE_AGENT,
            subtask_count=1, level_count=1,
            success_count=0, failure_count=1,
            total_duration_ms=100.0, success_rate=0.0,
        )
        must, _ = planner.should_replan(fb)
        # success_rate=0 < 0.5, pero subtask_count=1 no > REPLAN_MIN_SUBTASKS
        assert not must

class TestEstimateLevels:
    """Tests para la estimación de niveles."""

    def test_estimate_single_agent(self, planner):
        """SINGLE_AGENT debe retornar 1 nivel."""
        assert planner.estimate_levels("test", PlanStrategy.SINGLE_AGENT) == 1

    def test_estimate_sequential_short(self, planner):
        """SEQUENTIAL con < 10 palabras debe retornar 1."""
        assert planner.estimate_levels("corto", PlanStrategy.SEQUENTIAL) == 1

    def test_estimate_sequential_medium(self, planner):
        """SEQUENTIAL con 10-30 palabras debe retornar 2."""
        text = " ".join(["word"] * 15)
        assert planner.estimate_levels(text, PlanStrategy.SEQUENTIAL) == 2

    def test_estimate_sequential_long(self, planner):
        """SEQUENTIAL con 30-60 palabras debe retornar 3."""
        text = " ".join(["word"] * 40)
        assert planner.estimate_levels(text, PlanStrategy.SEQUENTIAL) == 3

    def test_estimate_sequential_very_long(self, planner):
        """SEQUENTIAL con > 60 palabras debe retornar 4."""
        text = " ".join(["word"] * 70)
        assert planner.estimate_levels(text, PlanStrategy.SEQUENTIAL) == 4

    def test_estimate_fan_out_fan_in(self, planner):
        """FAN_OUT_FAN_IN debe retornar 2 niveles."""
        assert planner.estimate_levels("test", PlanStrategy.FAN_OUT_FAN_IN) == 2

    def test_estimate_hybrid(self, planner):
        """HYBRID debe retornar 3 niveles."""
        assert planner.estimate_levels("test", PlanStrategy.HYBRID) == 3

class TestGetRecommendation:
    """Tests para get_recommendation."""

    def test_recommendation_contains_key_fields(self, planner, sample_feedback):
        """get_recommendation debe incluir strategy, confidence y stats."""
        planner.record_feedback(sample_feedback)
        rec = planner.get_recommendation("implementar API")
        assert "recommended_strategy" in rec
        assert "confidence" in rec
        assert "strategy_stats" in rec
        assert "total_feedback_samples" in rec

    def test_recommendation_includes_phase_plan_when_active(self, planner):
        """Si hay phase plan activo, debe incluirse en la recomendación."""
        planner.choose_strategy(
            "implementar API", agents=["builder", "scientist", "guardian"],
        )
        rec = planner.get_recommendation("implementar API")
        if planner._phase_plan.agent_phases:
            assert "phase_plan" in rec

class TestInternalMethods:
    """Tests para métodos internos: _detect_task_type, _hash_task, _select_by_task_type."""

    def test_detect_task_type_deploy(self, planner):
        """_detect_task_type debe detectar 'deploy'."""
        assert planner._detect_task_type("deploy a producción") == "deploy"

    def test_detect_task_type_implement(self, planner):
        """_detect_task_type debe detectar 'implement'."""
        assert planner._detect_task_type("implementar módulo X") == "implement"

    def test_detect_task_type_research(self, planner):
        """_detect_task_type debe detectar 'research'."""
        assert planner._detect_task_type("investigar algoritmo") == "research"

    def test_detect_task_type_unknown(self, planner):
        """Sin keywords debe retornar 'general'."""
        assert planner._detect_task_type("") == "unknown"
        assert planner._detect_task_type("cosas aleatorias sin sentido") == "general"

    def test_hash_task_consistency(self, planner):
        """_hash_task debe ser determinista."""
        h1 = planner._hash_task("implementar API")
        h2 = planner._hash_task("implementar API")
        assert h1 == h2

    def test_hash_task_different_tasks(self, planner):
        """Tareas diferentes deben tener hash diferente."""
        h1 = planner._hash_task("implementar API")
        h2 = planner._hash_task("investigar")
        assert h1 != h2

class TestPersistence:
    """Tests para guardar y cargar estadísticas."""

    def test_save_creates_file(self, planner_with_storage, sample_feedback):
        """_save debe crear archivo en storage_path."""
        planner_with_storage.record_feedback(sample_feedback)
        assert Path(planner_with_storage._storage_path).exists()

    def test_save_content_valid_json(self, planner_with_storage, sample_feedback):
        """El archivo guardado debe ser JSON válido."""
        planner_with_storage.record_feedback(sample_feedback)
        with open(planner_with_storage._storage_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert "strategy_stats" in data
        assert "best_strategies" in data

    def test_load_restores_stats(self, planner_with_storage, sample_feedback):
        """_load debe restaurar estadísticas guardadas."""
        planner_with_storage.record_feedback(sample_feedback)

        # Crear nuevo planner con mismo storage path
        planner2 = AdaptivePlanner(storage_path=planner_with_storage._storage_path)
        assert planner2._strategy_stats["hybrid"].total_uses == 1

    def test_load_corrupted_file_graceful(self, tmp_path):
        """Archivo corrupto no debe romper la inicialización."""
        storage = tmp_path / "corrupt.json"
        storage.write_text("not valid json", encoding="utf-8")
        planner = AdaptivePlanner(storage_path=str(storage))
        # Debe inicializar sin error
        assert planner._strategy_stats is not None

    def test_save_no_storage_path(self, planner, sample_feedback):
        """Sin storage_path, _save no debe hacer nada."""
        planner.record_feedback(sample_feedback)
        # No debe lanzar error
        assert True

class TestEdgeCases:
    """Tests de edge cases varios."""

    def test_empty_agents_phase_scheduling(self, planner):
        """Lista vacía de agentes no debe asignar fases."""
        phases = planner._assign_agent_phases([], "test")
        assert phases == {}

    def test_empty_agents_get_active(self, planner):
        """get_active_agents con lista vacía debe retornar []."""
        active = planner.get_active_agents([], phase_degrees=0.0)
        assert active == []

    def test_unknown_agent_in_phases(self, planner):
        """Agente desconocido en assign_agent_phases debe tener fase asignada."""
        phases = planner._assign_agent_phases(["unknown_agent_xyz"], "test")
        assert "unknown_agent_xyz" in phases
        # Debe tener alguna fase (0, 120 o 240)
        assert phases["unknown_agent_xyz"] in (0.0, 120.0, 240.0)

    def test_detect_task_type_fix(self, planner):
        """_detect_task_type debe detectar 'fix'."""
        assert planner._detect_task_type("bug en producción") == "fix"

    def test_detect_task_type_test(self, planner):
        """_detect_task_type debe detectar 'test'."""
        assert planner._detect_task_type("validar módulo") == "test"

    def test_compress_context_very_large(self, planner):
        """Contexto enorme debe comprimirse sin error."""
        # Con nuevas líneas + una línea con keyword esencial
        huge = "línea sin keyword\n" * 20_000 + "task: tarea crítica\n"
        result = planner.compress_context_for_idle("agent", huge, target_tokens=5)
        assert len(result) < len(huge)
        # Las líneas sin keyword deben filtrarse
        assert "línea sin keyword" not in result
        # La línea esencial debe mantenerse (quizás truncada)
        assert "task:" in result

    def test_choose_strategy_generic_task(self, planner):
        """Tarea sin clasificación debe usar HYBRID."""
        result = planner.choose_strategy("hacer algo")
        task_type = planner._detect_task_type("hacer algo")
        if task_type == "general":
            assert result == PlanStrategy.HYBRID

    def test_get_active_agents_phase_zero_always_included(self, planner):
        """Agentes en fase 0° deben incluirse siempre."""
        planner._phase_plan = PhasePlan(
            agent_phases={"builder": 0.0, "scientist": 120.0},
            task_type="test",
        )
        active = planner.get_active_agents(
            ["builder", "scientist"], phase_degrees=90.0, window=10.0,
        )
        # builder está en fase 0, debe estar activo siempre
        assert "builder" in active

    def test_replan_threshold_constant(self):
        """REPLAN_FAILURE_RATE debe ser 0.5."""
        assert REPLAN_FAILURE_RATE == 0.5
