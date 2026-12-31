"""
Tests for AgentKpiTracker — KPI recording, querying, and dashboard summary.

Covers:
  - Dataclass record creation and to_lancedb_row()
  - AgentKpiTracker initialization with mocked store
  - record_agent_performance()
  - record_skill_effectiveness() (create + update paths)
  - record_telemetry_event()
  - record_session_kpi()
  - record_agent_interaction()
  - get_agent_rankings(), get_skill_rankings(), get_session_history()
  - get_dashboard_summary()
  - Telemetry OFF / BASIC / FULL filtering
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

from harness.memory_rag.agent_kpi_tracker import (
    COLL_AGENT_PERFORMANCE,
    COLL_SESSION_KPIS,
    COLL_SKILL_EFFECTIVENESS,
    AgentKpiTracker,
)
from harness.memory_rag.memory_config import MemoryConfig, TelemetryLevel


def _make_mock_store() -> MagicMock:
    """Create a mocked LanceVectorStore that records inserts and supports search."""
    store = MagicMock()
    store.list_collections.return_value = []
    store.search.return_value = []
    store.insert.return_value = ["mock-uuid"]

    # Track inserts for later inspection (side_effect-free to avoid recursion)
    store.inserted_rows = []

    def tracking_insert(collection, vec, rows, **kwargs):
        store.inserted_rows.extend(rows)
        return ["mock-uuid"]

    store.insert.side_effect = tracking_insert
    return store

def _dashboard_agent_rows() -> list[dict]:
    """Filas simuladas de desempeno de agentes para el dashboard."""
    return [
        {"agent_name": f"agent-{i}", "subtask_count": 10, "success_count": 9,
         "error_count": 1, "total_duration_ms": 10000.0,
         "metadata": json.dumps({"agent_name": f"agent-{i}"}), "score": 1.0}
        for i in range(3)
    ]


def _dashboard_skill_rows() -> list[dict]:
    """Filas simuladas de efectividad de skills para el dashboard."""
    return [
        {"skill_name": f"skill-{i}", "domain": "code", "agent": "test",
         "use_count": 5, "success_rate": 0.9, "avg_duration_ms": 100.0,
         "promotion_count": 0,
         "metadata": json.dumps({"skill_name": f"skill-{i}", "domain": "code", "agent": "test"}),
         "score": 1.0}
        for i in range(3)
    ]


def _dashboard_session_rows() -> list[dict]:
    """Filas simuladas de KPIs de sesiones para el dashboard."""
    return [
        {"session_id": f"s{i}", "task": "task", "project": "p",
         "status": "completed", "total_duration_ms": float(i * 10000),
         "total_subtasks": 5, "total_errors": 0, "success_rate": 1.0,
         "levels_completed": 1, "agents_involved": 1, "complexity": "low",
         "metadata": json.dumps({"session_id": f"s{i}"}), "score": 1.0}
        for i in range(5)
    ]


def _dashboard_search_side_effect(agent_rows, skill_rows, session_rows):
    """Devuelve un side_effect de search que segun coleccion retorna filas."""
    def search_side_effect(collection, *args, **kwargs):
        """Retorna las filas correspondientes a la coleccion consultada."""
        if collection == COLL_AGENT_PERFORMANCE:
            return agent_rows
        if collection == COLL_SKILL_EFFECTIVENESS:
            return skill_rows
        if collection == COLL_SESSION_KPIS:
            return session_rows
        return []

    return search_side_effect


def _find_row(rows, **filters):
    """Helper to find a row in inserted data matching filters."""
    for r in rows:
        if all(r.get(k) == v for k, v in filters.items()):
            return r
    return None

class TestRecordSessionKPI:
    def test_record_new_session_kpi(self):
        store = _make_mock_store()
        tracker = AgentKpiTracker(store=store)
        result = tracker.record_session_kpi(
            session_id="s1", task="implement API",
            total_duration_ms=150000.0, total_subtasks=5,
        )
        assert result == "mock-uuid"

    def test_record_session_kpi_creates_row(self):
        store = _make_mock_store()
        tracker = AgentKpiTracker(store=store)
        tracker.record_session_kpi(
            session_id="s1", task="implement API",
            total_duration_ms=150000.0, total_subtasks=5,
            status="completed", total_errors=1,
        )
        row = _find_row(store.inserted_rows, session_id="s1")
        assert row is not None
        assert row["total_duration_ms"] == 150000.0
        assert row["total_subtasks"] == 5
        assert row["status"] == "completed"

    def test_telemetry_off_returns_none(self):
        config = MemoryConfig(telemetry_level=TelemetryLevel.OFF)
        store = _make_mock_store()
        tracker = AgentKpiTracker(store=store, config=config)
        result = tracker.record_session_kpi(session_id="s1")
        assert result is None

    def test_update_existing_session_kpi(self):
        """When a session KPI already exists, it should be updated."""
        store = _make_mock_store()
        existing_id = "existing-session-1"
        existing_row = {
            "id": existing_id,
            "session_id": "s1",
            "status": "running",
            "total_duration_ms": 50000.0,
            "metadata": json.dumps({"session_id": "s1"}),
            "score": 1.0,
        }
        store.search.return_value = [existing_row]

        tracker = AgentKpiTracker(store=store)
        result = tracker.record_session_kpi(
            session_id="s1", task="implement API",
            total_duration_ms=150000.0, status="completed",
        )
        assert result == existing_id
        store.update_records.assert_called_once()

class TestRecordAgentInteraction:
    def test_record_interaction_full(self):
        config = MemoryConfig(telemetry_level=TelemetryLevel.FULL)
        store = _make_mock_store()
        tracker = AgentKpiTracker(store=store, config=config)
        result = tracker.record_agent_interaction(
            session_id="s1", from_agent="builder", to_agent="scientist",
        )
        assert result == "mock-uuid"

    def test_record_interaction_basic_returns_none(self):
        config = MemoryConfig(telemetry_level=TelemetryLevel.BASIC)
        store = _make_mock_store()
        tracker = AgentKpiTracker(store=store, config=config)
        result = tracker.record_agent_interaction(
            session_id="s1", from_agent="builder", to_agent="scientist",
        )
        assert result is None

    def test_record_interaction_off_returns_none(self):
        config = MemoryConfig(telemetry_level=TelemetryLevel.OFF)
        store = _make_mock_store()
        tracker = AgentKpiTracker(store=store, config=config)
        result = tracker.record_agent_interaction(
            session_id="s1", from_agent="builder", to_agent="scientist",
        )
        assert result is None

class TestGetAgentRankings:
    def test_returns_empty_when_no_data(self):
        store = _make_mock_store()
        store.search.return_value = []
        tracker = AgentKpiTracker(store=store)
        rankings = tracker.get_agent_rankings()
        assert rankings == []

    def test_aggregates_agent_stats(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"agent_name": "builder", "subtask_count": 10, "success_count": 8,
             "error_count": 2, "total_duration_ms": 50000.0,
             "metadata": json.dumps({"agent_name": "builder"}), "score": 1.0},
            {"agent_name": "builder", "subtask_count": 5, "success_count": 5,
             "error_count": 0, "total_duration_ms": 20000.0,
             "metadata": json.dumps({"agent_name": "builder"}), "score": 1.0},
            {"agent_name": "scientist", "subtask_count": 8, "success_count": 6,
             "error_count": 2, "total_duration_ms": 30000.0,
             "metadata": json.dumps({"agent_name": "scientist"}), "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        rankings = tracker.get_agent_rankings()
        assert len(rankings) == 2
        # Builder has higher success rate (13/15 ≈ 0.8667 vs 6/8 = 0.75)
        assert rankings[0]["agent_name"] == "builder"
        assert rankings[1]["agent_name"] == "scientist"
        assert rankings[0]["total_sessions"] == 2

    def test_min_sessions_filter(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"agent_name": "builder", "subtask_count": 5, "success_count": 5,
             "error_count": 0, "total_duration_ms": 10000.0,
             "metadata": json.dumps({"agent_name": "builder"}), "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        rankings = tracker.get_agent_rankings(min_sessions=2)
        assert rankings == []

    def test_search_failure_returns_empty(self):
        store = _make_mock_store()
        store.search.side_effect = Exception("DB error")
        tracker = AgentKpiTracker(store=store)
        rankings = tracker.get_agent_rankings()
        assert rankings == []

class TestGetSkillRankings:
    def test_returns_empty_when_no_data(self):
        store = _make_mock_store()
        store.search.return_value = []
        tracker = AgentKpiTracker(store=store)
        rankings = tracker.get_skill_rankings()
        assert rankings == []

    def test_returns_ranked_skills(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"skill_name": "rust-opt", "domain": "code", "agent": "scientist",
             "use_count": 10, "success_rate": 0.9, "avg_duration_ms": 100.0,
             "promotion_count": 2,
             "metadata": json.dumps({"skill_name": "rust-opt", "domain": "code", "agent": "scientist"}),
             "score": 1.0},
            {"skill_name": "test-gen", "domain": "code", "agent": "builder",
             "use_count": 5, "success_rate": 0.8, "avg_duration_ms": 200.0,
             "promotion_count": 1,
             "metadata": json.dumps({"skill_name": "test-gen", "domain": "code", "agent": "builder"}),
             "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        rankings = tracker.get_skill_rankings()
        assert len(rankings) == 2
        # Sorted by use_count descending
        assert rankings[0]["skill_name"] == "rust-opt"

    def test_search_failure_returns_empty(self):
        store = _make_mock_store()
        store.search.side_effect = Exception("DB error")
        tracker = AgentKpiTracker(store=store)
        rankings = tracker.get_skill_rankings()
        assert rankings == []

class TestGetSessionHistory:
    def test_returns_empty_when_no_data(self):
        store = _make_mock_store()
        store.search.return_value = []
        tracker = AgentKpiTracker(store=store)
        history = tracker.get_session_history()
        assert history == []

    def test_returns_sessions(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"session_id": "s1", "task": "API", "project": "p1",
             "status": "completed", "total_duration_ms": 100000.0,
             "total_subtasks": 5, "total_errors": 0, "success_rate": 1.0,
             "levels_completed": 3, "agents_involved": 2, "complexity": "medium",
             "metadata": json.dumps({"session_id": "s1"}), "score": 1.0},
            {"session_id": "s2", "task": "test", "project": "p1",
             "status": "failed", "total_duration_ms": 50000.0,
             "total_subtasks": 3, "total_errors": 2, "success_rate": 0.5,
             "levels_completed": 1, "agents_involved": 1, "complexity": "low",
             "metadata": json.dumps({"session_id": "s2"}), "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        history = tracker.get_session_history()
        assert len(history) == 2

    def test_filters_by_status(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"session_id": "s1", "status": "completed",
             "total_duration_ms": 100000.0, "total_subtasks": 5,
             "total_errors": 0, "success_rate": 1.0,
             "levels_completed": 3, "agents_involved": 2, "complexity": "medium",
             "task": "", "project": "",
             "metadata": json.dumps({"session_id": "s1"}), "score": 1.0},
            {"session_id": "s2", "status": "failed",
             "total_duration_ms": 50000.0, "total_subtasks": 3,
             "total_errors": 2, "success_rate": 0.5,
             "levels_completed": 1, "agents_involved": 1, "complexity": "low",
             "task": "", "project": "",
             "metadata": json.dumps({"session_id": "s2"}), "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        history = tracker.get_session_history(status="completed")
        assert len(history) == 1
        assert history[0]["session_id"] == "s1"

    def test_search_failure_returns_empty(self):
        store = _make_mock_store()
        store.search.side_effect = Exception("DB error")
        tracker = AgentKpiTracker(store=store)
        history = tracker.get_session_history()
        assert history == []

    def test_sorted_by_duration_desc(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"session_id": "s1", "status": "completed",
             "total_duration_ms": 50000.0, "total_subtasks": 3,
             "total_errors": 0, "success_rate": 1.0,
             "levels_completed": 1, "agents_involved": 1, "complexity": "low",
             "task": "", "project": "",
             "metadata": json.dumps({"session_id": "s1"}), "score": 1.0},
            {"session_id": "s2", "status": "completed",
             "total_duration_ms": 100000.0, "total_subtasks": 5,
             "total_errors": 0, "success_rate": 1.0,
             "levels_completed": 3, "agents_involved": 2, "complexity": "medium",
             "task": "", "project": "",
             "metadata": json.dumps({"session_id": "s2"}), "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        history = tracker.get_session_history()
        # Longer duration first
        assert history[0]["session_id"] == "s2"

class TestGetDashboardSummary:
    def test_empty_dashboard(self):
        store = _make_mock_store()
        store.search.return_value = []
        tracker = AgentKpiTracker(store=store)
        summary = tracker.get_dashboard_summary()
        assert summary["total_agents_tracked"] == 0
        assert summary["total_skills_tracked"] == 0
        assert summary["recent_sessions"] == []

    def test_dashboard_with_data(self):
        store = _make_mock_store()
        agent_rows = _dashboard_agent_rows()
        skill_rows = _dashboard_skill_rows()
        session_rows = _dashboard_session_rows()
        store.search.side_effect = _dashboard_search_side_effect(
            agent_rows, skill_rows, session_rows
        )
        tracker = AgentKpiTracker(store=store)
        summary = tracker.get_dashboard_summary()
        assert summary["total_agents_tracked"] == 3
        assert len(summary["top_agents"]) == 3
        assert summary["total_skills_tracked"] == 3
        assert len(summary["top_skills"]) == 3
        assert len(summary["recent_sessions"]) == 5

class TestFindSkillRecord:
    def test_find_existing_skill(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"skill_name": "rust-opt", "domain": "code", "agent": "scientist",
             "use_count": 5, "metadata": json.dumps({"skill_name": "rust-opt", "domain": "code", "agent": "scientist"}),
             "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        result = tracker._find_skill_record("rust-opt", "code", "scientist")
        assert result is not None
        assert result["skill_name"] == "rust-opt"

    def test_find_non_existent_skill(self):
        store = _make_mock_store()
        store.search.return_value = []
        tracker = AgentKpiTracker(store=store)
        result = tracker._find_skill_record("nonexistent", "code", "test")
        assert result is None

class TestFindSessionKPI:
    def test_find_existing_session(self):
        store = _make_mock_store()
        store.search.return_value = [
            {"session_id": "s1", "status": "running",
             "metadata": json.dumps({"session_id": "s1"}), "score": 1.0},
        ]
        tracker = AgentKpiTracker(store=store)
        result = tracker._find_session_kpi("s1")
        assert result is not None
        assert result["session_id"] == "s1"

    def test_find_non_existent_session(self):
        store = _make_mock_store()
        store.search.return_value = []
        tracker = AgentKpiTracker(store=store)
        result = tracker._find_session_kpi("nonexistent")
        assert result is None

class TestInsert:
    def test_insert_creates_row(self):
        store = _make_mock_store()
        tracker = AgentKpiTracker(store=store)
        row = {"test": "data"}
        result = tracker._insert("test_collection", row)
        assert result == "mock-uuid"
        store.insert.assert_called_once()

    def test_insert_failure_returns_none(self):
        store = _make_mock_store()
        store.insert.side_effect = Exception("insert failed")
        tracker = AgentKpiTracker(store=store)
        result = tracker._insert("test_collection", {"test": "data"})
        assert result is None
