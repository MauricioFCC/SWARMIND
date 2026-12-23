"""Tests asesinos de mutantes en recording y knowledge_graph (memory_rag).

Cubren valores por defecto de firmas, ramas de actualizacion y fallbacks que
la suite existente no ejercitaba; cada assert pincha un mutante AST concreto.
"""

from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest

from harness.memory_rag.agent_kpi_tracker import (
    COLL_AGENT_INTERACTIONS,
    COLL_AGENT_PERFORMANCE,
    COLL_SESSION_KPIS,
    COLL_SKILL_EFFECTIVENESS,
    COLL_TELEMETRY_EVENTS,
    AgentKpiTracker,
)
from harness.memory_rag.knowledge_graph import KnowledgeGraph
from harness.memory_rag.memory_config import MemoryConfig, TelemetryLevel


def _tracker(level: TelemetryLevel = TelemetryLevel.FULL) -> tuple[AgentKpiTracker, MagicMock]:
    """Crea tracker con store mock que captura inserts y updates."""
    store = MagicMock()
    store.list_collections.return_value = []
    store.search.return_value = []
    store.insert.return_value = ["id-1"]
    store.inserted = []
    store.updated = []

    def tracking_insert(collection, vec, rows, **kwargs):
        store.inserted.append((collection, rows[0]))
        return ["id-1"]

    def tracking_update(collection, filters, updates):
        store.updated.append((collection, filters, updates))
        return 1

    store.insert.side_effect = tracking_insert
    store.update_records.side_effect = tracking_update
    return AgentKpiTracker(store=store, config=MemoryConfig(telemetry_level=level)), store


def test_record_agent_performance_minimal_defaults() -> None:
    """Sin opcionales: todos los defaults de firma se persisten tal cual."""
    tracker, store = _tracker()
    assert tracker.record_agent_performance("s1", "builder") == "id-1"
    collection, row = store.inserted[-1]
    assert collection == COLL_AGENT_PERFORMANCE
    assert row["subtask_count"] == 0
    assert row["success_count"] == 0
    assert row["error_count"] == 0
    assert row["total_duration_ms"] == pytest.approx(0.0)
    assert row["avg_latency_ms"] == pytest.approx(0.0)
    assert row["success_rate"] == pytest.approx(1.0)
    assert row["tokens_input"] == 0
    assert row["tokens_output"] == 0
    assert row["pipeline_type"] == ""
    assert row["complexity_score"] == pytest.approx(0.0)
    assert row["task"] == ""
    assert json.loads(row["metadata"]) == {}


def test_agent_performance_success_rate_auto_y_explicita() -> None:
    """Calcula success_rate si es None y respeta el valor explicito."""
    tracker, store = _tracker()
    tracker.record_agent_performance(
        "s1", "builder", subtask_count=4, success_count=1
    )
    assert store.inserted[-1][1]["success_rate"] == pytest.approx(0.25)
    tracker.record_agent_performance(
        "s1", "builder", subtask_count=4, success_count=1, success_rate=0.9
    )
    assert store.inserted[-1][1]["success_rate"] == pytest.approx(0.9)


def test_record_skill_effectiveness_defaults_y_fallo() -> None:
    """Defaults de creacion y success False/True en skill effectiveness."""
    tracker, store = _tracker()
    assert tracker.record_skill_effectiveness("sk", "dom") == "id-1"
    collection, row = store.inserted[-1]
    assert collection == COLL_SKILL_EFFECTIVENESS
    assert row["agent"] == ""
    assert row["use_count"] == 1
    assert row["success_rate"] == pytest.approx(1.0)
    assert row["avg_duration_ms"] == pytest.approx(0.0)
    assert row["avg_tokens_saved"] == 0
    assert row["promotion_count"] == 0
    assert json.loads(row["metadata"]) == {}
    tracker.record_skill_effectiveness(
        "sk2", "dom", use_count=3, success=False, promoted=True
    )
    assert store.inserted[-1][1]["use_count"] == 3
    assert store.inserted[-1][1]["success_rate"] == pytest.approx(0.0)
    assert store.inserted[-1][1]["promotion_count"] == 1


def test_build_skill_updates_defaults_y_existentes() -> None:
    """Calcula acumulados con defaults y con valores previos."""
    _tracker()
    base = AgentKpiTracker._build_skill_updates({}, 10.0, 5, False, True)
    assert base["use_count"] == 1
    assert base["success_rate"] == pytest.approx(1.0)
    assert base["avg_duration_ms"] == pytest.approx(10.0)
    assert base["avg_tokens_saved"] == 5
    assert base["promotion_count"] == 0
    existing = {
        "use_count": 5, "success_rate": 0.8, "avg_duration_ms": 200.0,
        "avg_tokens_saved": 100, "promotion_count": 1,
    }
    upd = AgentKpiTracker._build_skill_updates(existing, 300.0, 50, True, False)
    assert upd["use_count"] == 6
    assert upd["success_rate"] == pytest.approx(4 / 6, abs=1e-4)
    assert upd["avg_duration_ms"] == pytest.approx((200.0 * 5 + 300.0) / 6, abs=0.01)
    assert upd["avg_tokens_saved"] == 150
    assert upd["promotion_count"] == 2


def test_find_skill_record_metadata_json_y_fallback() -> None:
    """Busca skill por metadata JSON, por campos top-level e ignora invalidos."""
    tracker, store = _tracker()
    store.search.return_value = [
        {"metadata": "no-json", "skill_name": "sk", "domain": "dom", "agent": "a"},
        {"metadata": json.dumps({"skill_name": "sk", "domain": "dom", "agent": "a"})},
    ]
    row = tracker._find_skill_record("sk", "dom", "a")
    assert row is not None and "metadata" in row


def test_record_telemetry_defaults_y_filtro_basico() -> None:
    """BASIC filtra eventos no importantes; FULL persiste defaults."""
    basic, basic_store = _tracker(TelemetryLevel.BASIC)
    assert basic.record_telemetry_event("info", session_id="s") is None
    assert basic.record_telemetry_event("error", session_id="s") == "id-1"
    full, full_store = _tracker(TelemetryLevel.FULL)
    assert full.record_telemetry_event("info", session_id="s") == "id-1"
    collection, row = full_store.inserted[-1]
    assert collection == COLL_TELEMETRY_EVENTS
    assert row["agent"] == ""
    assert row["level"] == "info"
    assert row["message"] == ""
    assert row["duration_ms"] == pytest.approx(0.0)
    assert row["status"] == "success"
    assert json.loads(row["tags"]) == []
    assert json.loads(row["metadata"]) == {}
    assert basic_store.inserted[-1][1]["event_type"] == "error"


@pytest.mark.parametrize(
    "event_type",
    [
        "error", "warning", "plan_created", "plan_complete",
        "circuit_breaker_open", "stall_detected", "level_timeout",
        "session_failed", "session_aborted",
    ],
)
def test_is_important_event_catalogo(event_type: str) -> None:
    """Todos los eventos importantes se aceptan; info generico no."""
    assert AgentKpiTracker._is_important_event(event_type, "info")
    assert not AgentKpiTracker._is_important_event("otro", "info")
    assert AgentKpiTracker._is_important_event("otro", "warning")


def test_record_session_kpi_defaults_e_update() -> None:
    """Crea KPI de sesion con defaults y actualiza si ya existe."""
    tracker, store = _tracker()
    assert tracker.record_session_kpi("s1") == "id-1"
    collection, row = store.inserted[-1]
    assert collection == COLL_SESSION_KPIS
    assert row["task"] == ""
    assert row["project"] == ""
    assert row["status"] == "completed"
    assert row["total_duration_ms"] == pytest.approx(0.0)
    assert row["total_subtasks"] == 0
    assert row["total_errors"] == 0
    assert row["total_warnings"] == 0
    assert row["success_rate"] == pytest.approx(1.0)
    assert row["levels_completed"] == 0
    assert row["agents_involved"] == 0
    assert row["pipeline_type"] == "" and row["complexity"] == ""
    assert json.loads(row["metadata"]) == {}
    store.search.return_value = [{"id": "kpi-1", "session_id": "s1"}]
    assert tracker.record_session_kpi("s1") == "kpi-1"
    assert store.updated[-1][0] == COLL_SESSION_KPIS
    assert store.updated[-1][1] == {"id": "kpi-1"}


def test_record_agent_interaction_requiere_full_y_defaults() -> None:
    """Interacciones solo con FULL y con defaults de firma."""
    basic, _ = _tracker(TelemetryLevel.BASIC)
    assert basic.record_agent_interaction("s", "a", "b") is None
    full, store = _tracker(TelemetryLevel.FULL)
    assert full.record_agent_interaction("s", "a", "b") == "id-1"
    collection, row = store.inserted[-1]
    assert collection == COLL_AGENT_INTERACTIONS
    assert row["message_type"] == "request"
    assert row["subtask_id"] == ""
    assert row["duration_ms"] == pytest.approx(0.0)
    assert row["success"] is True
    assert json.loads(row["metadata"]) == {}


def test_knowledge_graph_defaults_y_edge_fallbacks() -> None:
    """connect/query usan weight 1.0 y metadata {}; stats vacio exacto."""
    kg = KnowledgeGraph()
    assert kg.get_stats() == {"nodes": 0, "edges": 0, "types": {}}
    kg.connect("concept:a", "skill:b", "uses")
    found = kg.query("concept:a")
    assert found == [{
        "node": "skill:b", "type": "skill", "relation": "uses",
        "weight": 1.0, "metadata": {},
    }]
    stats = kg.get_stats()
    assert stats["nodes"] == 2 and stats["edges"] == 1
    assert stats["types"] == {"concept": 1, "skill": 1}
    assert stats["relations"] == {"uses": 1}
    assert kg.query("no:existe") == []


def test_knowledge_graph_path_filtros_y_save_sin_path(tmp_path) -> None:
    """find_path, neighbors, metadata y save sin path (fallback)."""
    kg = KnowledgeGraph()
    kg.add_node("concept:b", "concept", {"tag": "x"})
    kg.connect("concept:a", "concept:b", "rel")
    assert kg.neighbors("no:existe") == []
    assert kg.find_path("concept:a", "no:existe") == []
    paths = kg.find_path("concept:a", "concept:b")
    assert paths == [[{
        "source": "concept:a", "target": "concept:b", "relation": "rel",
    }]]
    assert kg.search_by_metadata("tag", "x") == ["concept:b"]
    assert kg.search_by_metadata("tag", "x", node_type="skill") == []
    kg.save()
    target = tmp_path / "graph.json"
    kg.save(target)
    assert target.is_file()
    assert "concept:a" in target.read_text(encoding="utf-8")
