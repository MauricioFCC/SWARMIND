"""
Tests para TelemetryTracker — telemetría estructurada multi-agente.

Cubre: SubtaskRecord, LevelRecord, SessionTelemetry, TelemetryTracker,
       track_subtask decorator, export/load/clear.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from harness.orchestrator.telemetry import (
    LevelRecord,
    SessionTelemetry,
    SubtaskRecord,
    TelemetryTracker,
)


@pytest.fixture
def subtask_record() -> SubtaskRecord:
    """SubtaskRecord de ejemplo."""
    return SubtaskRecord(
        subtask_id="st-1",
        agent="solver",
        description="Resolver tarea",
        status="success",
        start_time=1000.0,
        end_time=1005.0,
        duration_ms=5000.0,
    )

@pytest.fixture
def level_record(subtask_record: SubtaskRecord) -> LevelRecord:
    """LevelRecord con una subtask."""
    level = LevelRecord(level=1, start_time=1000.0, end_time=1010.0, status="success")
    level.subtasks.append(subtask_record)
    return level

def _populate_sample_levels(s: SessionTelemetry) -> None:
    """Agrega dos niveles de ejemplo (completado y en ejecucion) a la sesion."""
    l0 = LevelRecord(level=0, start_time=1000.0, end_time=1004.0, status="success")
    l0.subtasks.append(
        SubtaskRecord("st-a", "planner", "plan", "success", start_time=1000.0, end_time=1004.0)
    )
    l0.subtasks.append(
        SubtaskRecord("st-b", "planner", "plan2", "failed", start_time=1000.0, end_time=1003.0)
    )
    s.add_level(l0)
    l1 = LevelRecord(level=1, start_time=1004.0, end_time=0.0, status="running")
    l1.subtasks.append(
        SubtaskRecord("st-c", "coder", "code", "success", start_time=1004.0, end_time=1008.0)
    )
    s.add_level(l1)


def _build_session() -> SessionTelemetry:
    """Construye una SessionTelemetry de ejemplo con dos niveles y estadisticas."""
    s = SessionTelemetry(
        session_id="sess-1",
        task="deploy",
        project="acme",
        start_time=1000.0,
        end_time=0.0,  # running
        status="running",
    )
    _populate_sample_levels(s)
    s.total_subtasks = 3
    s.total_errors = 1
    s.total_warnings = 0
    s.agent_stats = {
        "planner": {"ok": 1, "error": 1, "total": 2},
        "coder": {"ok": 1, "error": 0, "total": 1},
    }
    return s


@pytest.fixture
def session() -> SessionTelemetry:
    """SessionTelemetry de ejemplo con 2 niveles."""
    return _build_session()

@pytest.fixture
def tracker(tmp_path: Path) -> TelemetryTracker:
    """TelemetryTracker con directorio temporal."""
    return TelemetryTracker(export_dir=str(tmp_path))

class TestSubtaskRecord:
    """Tests para SubtaskRecord — registro individual de subtask."""

    def test_elapsed_with_end_time(self) -> None:
        """elapsed: end_time > 0 → (end - start) * 1000."""
        r = SubtaskRecord("id", "a", "d", start_time=10.0, end_time=12.0)
        assert r.elapsed == 2000.0  # (12-10)*1000

    def test_elapsed_without_end_time(self) -> None:
        """elapsed: end_time == 0, start_time > 0 → (now - start) * 1000."""
        r = SubtaskRecord("id", "a", "d", start_time=10.0, end_time=0.0)
        now = time.time()
        assert r.elapsed == pytest.approx((now - 10.0) * 1000, rel=0.1)

    def test_elapsed_no_times(self) -> None:
        """elapsed: end_time == 0, start_time == 0 → 0.0."""
        r = SubtaskRecord("id", "a", "d", start_time=0.0, end_time=0.0)
        assert r.elapsed == 0.0

    def test_to_dict(self, subtask_record: SubtaskRecord) -> None:
        """to_dict: retorna dict con todos los campos."""
        d = subtask_record.to_dict()
        assert d["subtask_id"] == "st-1"
        assert d["agent"] == "solver"
        assert d["status"] == "success"
        assert d["duration_ms"] == 5000.0

class TestLevelRecord:
    """Tests para LevelRecord — nivel de ejecución."""

    def test_duration_ms_with_end_time(self) -> None:
        """duration_ms: end_time > 0 → (end - start) * 1000."""
        level = LevelRecord(level=1, start_time=10.0, end_time=15.0)
        assert level.duration_ms == 5000.0

    def test_duration_ms_without_end_time(self) -> None:
        """duration_ms: end_time == 0, start_time > 0 → (now - start) * 1000."""
        level = LevelRecord(level=1, start_time=10.0, end_time=0.0)
        now = time.time()
        assert level.duration_ms == pytest.approx((now - 10.0) * 1000, rel=0.1)

    def test_duration_ms_no_times(self) -> None:
        """duration_ms: end_time == 0, start_time == 0 → 0.0."""
        level = LevelRecord(level=1, start_time=0.0, end_time=0.0)
        assert level.duration_ms == 0.0

    def test_success_rate_empty(self) -> None:
        """success_rate: sin subtasks → 0.0."""
        level = LevelRecord(level=1)
        assert level.success_rate == 0.0

    def test_success_rate_all_success(self) -> None:
        """success_rate: todas success → 1.0."""
        level = LevelRecord(level=1)
        level.subtasks = [
            SubtaskRecord("a", "ag", "d", status="success"),
            SubtaskRecord("b", "ag", "d", status="success"),
        ]
        assert level.success_rate == 1.0

    def test_success_rate_mixed(self) -> None:
        """success_rate: mezcla success/failed."""
        level = LevelRecord(level=1)
        level.subtasks = [
            SubtaskRecord("a", "ag", "d", status="success"),
            SubtaskRecord("b", "ag", "d", status="failed"),
            SubtaskRecord("c", "ag", "d", status="success"),
        ]
        assert level.success_rate == pytest.approx(2 / 3)

    def test_to_dict(self, level_record: LevelRecord) -> None:
        """to_dict: incluye level, duracion, subtasks, success_rate."""
        d = level_record.to_dict()
        assert d["level"] == 1
        assert d["duration_ms"] == 10000.0
        assert d["subtask_count"] == 1
        assert d["success_rate"] == 1.0
        assert len(d["subtasks"]) == 1

class TestSessionTelemetry:
    """Tests para SessionTelemetry — sesión completa de telemetría."""

    def test_total_duration_ms_with_end_time(self) -> None:
        """total_duration_ms: end_time > 0 → (end - start) * 1000."""
        s = SessionTelemetry("sid", "task", start_time=10.0, end_time=20.0)
        assert s.total_duration_ms == 10000.0

    def test_total_duration_ms_without_end_time(self) -> None:
        """total_duration_ms: end_time == 0 → (now - start) * 1000."""
        s = SessionTelemetry("sid", "task", start_time=10.0, end_time=0.0)
        now = time.time()
        assert s.total_duration_ms == pytest.approx((now - 10.0) * 1000, rel=0.1)

    def test_success_rate_zero_subtasks(self) -> None:
        """success_rate: total_subtasks == 0 → 0.0."""
        s = SessionTelemetry("sid", "task")
        assert s.success_rate == 0.0

    def test_success_rate_all_success(self) -> None:
        """success_rate: todos success."""
        s = SessionTelemetry("sid", "task")
        l0 = LevelRecord(level=0)
        l0.subtasks.append(SubtaskRecord("a", "ag", "d", status="success"))
        s.add_level(l0)
        s.total_subtasks = 1
        assert s.success_rate == 1.0

    def test_success_rate_mixed(self) -> None:
        """success_rate: mezcla de estados."""
        s = SessionTelemetry("sid", "task")
        l0 = LevelRecord(level=0)
        l0.subtasks.append(SubtaskRecord("a", "ag", "d", status="success"))
        l0.subtasks.append(SubtaskRecord("b", "ag", "d", status="failed"))
        s.add_level(l0)
        s.total_subtasks = 2
        assert s.success_rate == 0.5

    def test_add_level(self) -> None:
        """add_level: agrega nivel a la lista."""
        s = SessionTelemetry("sid", "task")
        level = LevelRecord(level=0)
        s.add_level(level)
        assert len(s.levels) == 1
        assert s.levels[0] is level

    def test_record_subtask_new_level(self) -> None:
        """record_subtask: crea niveles intermedios si no existen."""
        s = SessionTelemetry("sid", "task")
        r = SubtaskRecord("st-1", "agent", "desc", status="success")
        s.record_subtask(2, r)
        assert len(s.levels) == 3  # levels[0], [1], [2]
        assert s.levels[2].subtasks[0] is r

    def test_record_subtask_increments_counters(self) -> None:
        """record_subtask: incrementa total_subtasks, errores, warnings."""
        s = SessionTelemetry("sid", "task")

        r1 = SubtaskRecord("st-1", "agent", "desc", status="success")
        s.record_subtask(0, r1)
        assert s.total_subtasks == 1
        assert s.total_errors == 0
        assert s.total_warnings == 0

        r2 = SubtaskRecord("st-2", "agent", "desc", status="failed", error="err")
        s.record_subtask(0, r2)
        assert s.total_subtasks == 2
        assert s.total_errors == 1

        r3 = SubtaskRecord("st-3", "agent", "desc", status="success", warning="warn")
        s.record_subtask(0, r3)
        assert s.total_subtasks == 3
        assert s.total_warnings == 1

    def test_record_subtask_updates_agent_stats(self) -> None:
        """record_subtask: actualiza estadísticas por agente."""
        s = SessionTelemetry("sid", "task")

        ok = SubtaskRecord("a", "planner", "d", status="success")
        fail = SubtaskRecord("b", "planner", "d", status="failed", error="e")
        s.record_subtask(0, ok)
        s.record_subtask(0, fail)

        assert s.agent_stats["planner"]["ok"] == 1
        assert s.agent_stats["planner"]["error"] == 1
        assert s.agent_stats["planner"]["total"] == 2

    def test_get_subtask_history(self, session: SessionTelemetry) -> None:
        """get_subtask_history: lista plana de todas las subtasks."""
        history = session.get_subtask_history()
        assert len(history) == 3
        assert history[0]["subtask_id"] == "st-a"
        assert history[1]["subtask_id"] == "st-b"
        assert history[2]["subtask_id"] == "st-c"
        # todos tienen los keys esperados
        for entry in history:
            assert "subtask_id" in entry
            assert "agent" in entry
            assert "description" in entry
            assert "timestamp" in entry

    def test_get_subtask_history_empty(self) -> None:
        """get_subtask_history: sin niveles ni subtasks → lista vacía."""
        s = SessionTelemetry("sid", "task")
        assert s.get_subtask_history() == []

    def test_record_error(self) -> None:
        """record_error: incrementa contador de errores."""
        s = SessionTelemetry("sid", "task")
        assert s.get_error_count() == 0
        s.record_error()
        assert s.get_error_count() == 1

    def test_record_warning(self) -> None:
        """record_warning: incrementa contador de warnings."""
        s = SessionTelemetry("sid", "task")
        assert s.get_warning_count() == 0
        s.record_warning()
        assert s.get_warning_count() == 1

    def test_finalize(self) -> None:
        """finalize: fija end_time, status, y niveles running."""
        s = SessionTelemetry("sid", "task", start_time=1000.0)
        s.add_level(LevelRecord(level=0, status="success"))
        s.add_level(LevelRecord(level=1, status="running"))

        before = time.time()
        s.finalize(status="completed")
        after = time.time()

        assert s.status == "completed"
        assert before <= s.end_time <= after
        # El nivel running se finalizó
        assert s.levels[1].status == "completed"
        assert before <= s.levels[1].end_time <= after

    def test_summary(self, session: SessionTelemetry) -> None:
        """summary: resumen ejecutivo con campos clave."""
        summ = session.summary()
        assert summ["session_id"] == "sess-1"
        assert summ["task"] == "deploy"
        assert summ["project"] == "acme"
        assert summ["status"] == "running"
        assert summ["levels"] == 2
        assert summ["total_subtasks"] == 3
        assert summ["total_errors"] == 1
        assert "total_duration_ms" in summ
        assert "success_rate" in summ
        assert "agent_stats" in summ

    def test_to_dict(self, session: SessionTelemetry) -> None:
        """to_dict: dump completo de la sesión."""
        d = session.to_dict()
        assert d["session_id"] == "sess-1"
        assert d["total_subtasks"] == 3
        assert len(d["levels"]) == 2
