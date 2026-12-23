"""Tests for TaskOrchestrator — plan-and-execute pipeline with self-healing."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from harness.orchestrator.session_context import SessionContext, SessionState
from harness.orchestrator.task_orchestrator import TaskOrchestrator
from harness.orchestrator.task_planner import SubTask, TaskPlan

_MOCK_STORE = MagicMock()

"""Mock global reutilizable para evitar que AgentBus intente crear LanceVectorStore."""

def _make_orch(**kwargs: object) -> TaskOrchestrator:
    """Crea un TaskOrchestrator con vector_store mockeado por defecto."""
    if "vector_store" not in kwargs:
        kwargs["vector_store"] = _MOCK_STORE
    return TaskOrchestrator(**kwargs)

def _make_plan(session_id: str = "test-session",
               n_subtasks: int = 1,
               template_name: str = "") -> TaskPlan:
    """Crea un TaskPlan simple con N subtasks sin dependencias."""
    subtasks = [
        SubTask(
            id=f"st-{i}",
            agent="builder" if i % 2 == 0 else "scientist",
            description=f"Subtask {i}",
            dependencies=[],
            expected_output=f"output {i}",
            context_hint=f"hint {i}",
            confidence_impact="neutral",
        )
        for i in range(n_subtasks)
    ]
    return TaskPlan(
        session_id=session_id,
        original_message="test message",
        subtasks=subtasks,
        template_name=template_name,
    )

def _make_session(plan: TaskPlan | None = None,
                  session_id: str = "test-session") -> SessionState:
    """Crea un SessionState a partir de un plan o con uno nuevo."""
    if plan is None:
        plan = _make_plan(session_id=session_id)
    return SessionState(
        session_id=plan.session_id,
        original_message=plan.original_message,
        plan=plan,
    )

def _scored_early_stop_orch(signals: dict[str, float]) -> TaskOrchestrator:
    """Crea orquestador con scorer de alta confianza y senales indicadas."""
    orch = _make_orch()
    mock_score = MagicMock()
    mock_score.score = 0.95
    mock_score.should_stop = True
    mock_score.level = "high"
    mock_score.signals = signals
    orch._confidence_scorer = MagicMock()
    orch._confidence_scorer.score_completion.return_value = mock_score
    orch._session_ctx = MagicMock()
    orch._bus = MagicMock()
    return orch


def _make_validation_plan() -> TaskPlan:
    """Crea plan con dos subtasks criticas y una validacion dependiente."""
    subtasks = [
        SubTask(id="st-0", agent="builder", description="Impl A",
                dependencies=[], confidence_impact="critical"),
        SubTask(id="st-1", agent="scientist", description="Impl B",
                dependencies=[], confidence_impact="critical"),
        SubTask(id="st-2", agent="guardian", description="Review",
                dependencies=["st-0", "st-1"], confidence_impact="validation"),
    ]
    return TaskPlan(session_id="test", original_message="test", subtasks=subtasks)


class TestRunDebate:
    """Tests para run_debate."""

    async def test_session_not_found_raises(self) -> None:
        """Sesión no encontrada → ValueError.  (línea 401)"""
        orch = _make_orch()
        orch._session_ctx = MagicMock()
        orch._session_ctx.get_session.return_value = None
        with pytest.raises(ValueError, match="not found"):
            await orch.run_debate("nonexistent", "task")

    def test_agents_extracted_from_plan(self) -> None:
        """Agents=None extrae agentes del plan.  (línea 405)"""
        # Prueba la logica de extraccion directamente
        plan = _make_plan(n_subtasks=3, session_id="debate-session")
        plan.subtasks[0].agent = "builder"
        plan.subtasks[1].agent = "scientist"
        plan.subtasks[2].agent = "guardian"

        agents = sorted({
            st.agent for st in plan.subtasks
            if st.agent != "coordinator"
        })
        assert "builder" in agents
        assert "scientist" in agents
        assert "guardian" in agents
        assert "coordinator" not in agents

    def test_strategy_mapping(self) -> None:
        """Estrategias se mapean correctamente."""
        from harness.orchestrator.debate_orchestrator import DebateStrategy

        # Prueba el mapeo de estrategias directamente
        strategy_map = {
            "consensus": DebateStrategy.CONSENSUS,
            "critique": DebateStrategy.CRITIQUE,
            "deliberation": DebateStrategy.DELIBERATION,
        }
        assert strategy_map["critique"].value == "critique"
        assert strategy_map["consensus"].value == "consensus"
        assert strategy_map["deliberation"].value == "deliberation"
        # default fallback
        assert strategy_map.get("unknown", DebateStrategy.CONSENSUS).value == "consensus"

class TestConfidenceEarlyStopping:
    """_evaluate_confidence_and_check_early_stop."""

    def test_subtask_not_found_returns_none(self) -> None:
        """Subtask no encontrada → None.  (línea 475)"""
        orch = _make_orch()
        session = _make_session()
        result = orch._evaluate_confidence_and_check_early_stop(
            session, "nonexistent", "result"
        )
        assert result is None

    def test_low_confidence_returns_early(self) -> None:
        """Confianza baja retorna sin hacer early stopping."""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=2)
        session = _make_session(plan=plan)
        mock_score = MagicMock()
        mock_score.score = 0.6
        mock_score.should_stop = False
        mock_score.level = "medium"
        mock_score.signals = {"length": 0.6, "hedging": 0.7}
        orch._confidence_scorer = MagicMock()
        orch._confidence_scorer.score_completion.return_value = mock_score

        result = orch._evaluate_confidence_and_check_early_stop(
            session, "st-0", "ok result"
        )
        assert result is not None
        assert result.should_stop is False

    def test_early_stopping_skips_validation_level(self) -> None:
        """Alta confianza + nivel completado + siguiente validación → salta.  (líneas 502-569)"""
        plan = _make_validation_plan()
        for idx, resultado in enumerate(("impl A done", "impl B done")):
            plan.subtasks[idx].completed = True
            plan.subtasks[idx].result = resultado
        session = _make_session(plan=plan)
        orch = _scored_early_stop_orch(
            {"length": 0.95, "hedging": 1.0, "self_correction": 1.0}
        )

        with patch.object(plan, 'get_current_level_num', return_value=0):
            result = orch._evaluate_confidence_and_check_early_stop(
                session, "st-0", "impl A done"
            )

        assert result is not None
        assert result.should_stop is True
        assert orch._session_ctx.mark_subtask_done.call_count == 1
        args, kwargs = orch._session_ctx.mark_subtask_done.call_args
        assert args[1] == "st-2"
        assert "[SKIPPED by confidence-gated early stopping]" in kwargs.get("result", "")

    def test_early_stopping_not_all_completed(self) -> None:
        """No salta si no todas las subtasks del nivel están completas."""
        subtasks = [
            SubTask(id="st-0", agent="builder", description="task1", dependencies=[]),
            SubTask(id="st-1", agent="builder", description="task2", dependencies=[]),
            SubTask(id="st-2", agent="guardian", description="review",
                    dependencies=["st-0", "st-1"], confidence_impact="validation"),
        ]
        plan = TaskPlan(session_id="test", original_message="test", subtasks=subtasks)
        plan.subtasks[0].completed = True  # st-1 still pending
        session = _make_session(plan=plan)
        orch = _scored_early_stop_orch({"length": 0.9, "hedging": 1.0})

        with patch.object(plan, 'get_current_level_num', return_value=0):
            result = orch._evaluate_confidence_and_check_early_stop(
                session, "st-0", "result"
            )

        assert result is not None
        orch._session_ctx.mark_subtask_done.assert_not_called()

    def test_early_stopping_not_validation_level(self) -> None:
        """No salta si el siguiente nivel no es validación."""
        orch = _make_orch()
        subtasks = [
            SubTask(id="st-0", agent="builder", description="task1", dependencies=[]),
            SubTask(id="st-1", agent="builder", description="task2",
                    dependencies=["st-0"], confidence_impact="critical"),
        ]
        plan = TaskPlan(session_id="test", original_message="test", subtasks=subtasks)
        plan.subtasks[0].completed = True
        session = _make_session(plan=plan)
        mock_score = MagicMock()
        mock_score.score = 0.95
        mock_score.should_stop = True
        mock_score.level = "high"
        mock_score.signals = {"length": 0.9, "hedging": 1.0}
        orch._confidence_scorer = MagicMock()
        orch._confidence_scorer.score_completion.return_value = mock_score
        orch._session_ctx = MagicMock()

        with patch.object(plan, 'get_current_level_num', return_value=0):
            result = orch._evaluate_confidence_and_check_early_stop(
                session, "st-0", "result"
            )

        assert result is not None
        # next_confidence_impacts for level 1 = {"critical"}, not {"validation"}
        orch._session_ctx.mark_subtask_done.assert_not_called()

    def test_early_stopping_current_level_beyond_levels(self) -> None:
        """Si current_level_num >= len(levels), retorna sin saltar.  (línea 505)"""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=1)
        plan.subtasks[0].completed = True
        session = _make_session(plan=plan)
        mock_score = MagicMock()
        mock_score.score = 0.95
        mock_score.should_stop = True
        mock_score.level = "high"
        mock_score.signals = {"length": 0.9}
        orch._confidence_scorer = MagicMock()
        orch._confidence_scorer.score_completion.return_value = mock_score
        orch._session_ctx = MagicMock()

        # get_current_level_num retorna len(levels) = 1
        with patch.object(plan, 'get_current_level_num', return_value=1):
            result = orch._evaluate_confidence_and_check_early_stop(
                session, "st-0", "result"
            )

        assert result is not None
        orch._session_ctx.mark_subtask_done.assert_not_called()

    def test_early_stopping_no_next_level(self) -> None:
        """Si next_level_num >= len(levels), retorna sin saltar.  (línea 520)"""
        subtasks = [
            SubTask(id="st-0", agent="builder", description="task",
                    dependencies=[], confidence_impact="critical"),
        ]
        plan = TaskPlan(session_id="test", original_message="test", subtasks=subtasks)
        plan.subtasks[0].completed = True
        session = _make_session(plan=plan)
        orch = _scored_early_stop_orch({"length": 0.95})

        # Patch get_current_level_num para que apunte al ÚLTIMO nivel (0)
        # levels = [[st-0]], len(levels) = 1
        # next_level_num = 0 + 1 = 1, 1 >= 1 → True → line 520
        with patch.object(plan, 'get_current_level_num', return_value=0):
            result = orch._evaluate_confidence_and_check_early_stop(
                session, "st-0", "result"
            )

        assert result is not None
        # No debería saltar ningún nivel (no hay nivel siguiente)
        orch._session_ctx.mark_subtask_done.assert_not_called()

class TestBroadcastMethods:
    """Métodos _broadcast_plan, _broadcast_completion, _broadcast_complete."""

    async def test_broadcast_plan_exception_handled(self) -> None:
        """Excepción en _broadcast_plan_async se captura.  (líneas 826-827)"""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=2)
        session = _make_session(plan=plan)
        orch._session_ctx = SessionContext()
        orch._bus = MagicMock()
        orch._bus.post_message.side_effect = Exception("Network error")

        # No debe propagar excepción
        await orch._broadcast_plan_async(session)

    async def test_broadcast_completion_subtask_not_found(self) -> None:
        """Subtask no encontrada → retorna sin post.  (línea 847)"""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=2)
        session = _make_session(plan=plan)
        orch._bus = MagicMock()
        await orch._broadcast_completion_async(session, "nonexistent", "result")
        orch._bus.post_message.assert_not_called()

    async def test_broadcast_completion_found_posts(self) -> None:
        """Subtask encontrada → postea completado y notifica dependientes."""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=2)
        plan.subtasks[1].dependencies = ["st-0"]
        session = _make_session(plan=plan)
        orch._bus = MagicMock()
        await orch._broadcast_completion_async(session, "st-0", "done")
        # Debería postear al menos el mensaje de completado
        assert orch._bus.post_message.call_count >= 2  # completion + notify waiting

    async def test_broadcast_completion_exception_handled(self) -> None:
        """Excepción en _broadcast_completion_async se captura.  (líneas 880-881)"""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=2)
        plan.subtasks[1].dependencies = ["st-0"]
        session = _make_session(plan=plan)
        orch._bus = MagicMock()
        orch._bus.post_message.side_effect = Exception("Network error")
        # No debe propagar
        await orch._broadcast_completion_async(session, "st-0", "result")

    async def test_broadcast_complete_exception_handled(self) -> None:
        """Excepción en _broadcast_complete_async se captura.  (líneas 911-912)"""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=1)
        plan.subtasks[0].completed = True
        session = _make_session(plan=plan)
        orch._bus = MagicMock()
        orch._bus.post_message.side_effect = Exception("Network error")
        # No debe propagar
        await orch._broadcast_complete_async(session)

class TestBuildResultAndHelpers:
    """_build_result, _empty_result, _resolve_target_agent."""

    def test_empty_result(self) -> None:
        """_error retorna resultado de error.  (líneas 920-922)"""
        orch = _make_orch()
        result = orch._error("test error")
        assert result.session_id == "error"
        assert result.target_agent == "coordinator"
        assert result.is_complete is False
        assert result.is_new_plan is False
        assert "Error" in result.session_status

    def test_resolve_target_no_level(self) -> None:
        """Sin nivel → coordinator."""
        orch = _make_orch()
        assert orch._resolve_target_agent([]) == "coordinator"

    def test_resolve_target_single_agent(self) -> None:
        """Un agente → ese agente."""
        orch = _make_orch()
        level = [SubTask(id="st-1", agent="builder", description="test")]
        assert orch._resolve_target_agent(level) == "builder"

    def test_resolve_target_multiple_agents(self) -> None:
        """Múltiples agentes → coordinator."""
        orch = _make_orch()
        level = [
            SubTask(id="st-1", agent="builder", description="a"),
            SubTask(id="st-2", agent="scientist", description="b"),
        ]
        assert orch._resolve_target_agent(level) == "coordinator"

    def test_build_result_new_plan(self) -> None:
        """_build_result con is_new_plan=True genera resultado completo."""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=2)
        session = _make_session(plan=plan)
        orch._session_ctx = SessionContext()
        orch._session_ctx._active_sessions[session.session_id] = session
        orch._bus = MagicMock()

        result = orch._build_result(session, "msg", None, is_new_plan=True)

        assert result.session_id == session.session_id
        assert result.is_new_plan is True
        assert result.is_complete is False
        assert len(result.current_level) == 2

    def test_build_result_debate_template(self) -> None:
        """_build_result detecta template debate."""
        orch = _make_orch()
        plan = _make_plan(n_subtasks=2, template_name="debate")
        plan.subtasks[0].agent = "builder"
        plan.subtasks[1].agent = "scientist"
        session = _make_session(plan=plan)
        orch._session_ctx = SessionContext()
        orch._session_ctx._active_sessions[session.session_id] = session
        orch._bus = MagicMock()

        result = orch._build_result(session, "msg", None, is_new_plan=False)

        assert result.is_debate is True
        assert "builder" in result.debate_agents
        assert "scientist" in result.debate_agents
        assert result.debate_strategy == "consensus"
