"""Tests de handoff para runs largos (spec harness-evidence-suite, SP-06)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

from harness.orchestrator.longrun_handoff import (
    SCHEMA_VERSION,
    HandoffItem,
    HandoffState,
    advance_handoff,
    build_handoff,
    compact_handoff,
    load_handoff,
    validate_handoff,
    write_handoff,
)


def _sample() -> HandoffState:
    """Construye un handoff válido de ejemplo."""
    items = (
        HandoffItem("i1", "escribir modulo", "done", "pytest -q: 4 passed"),
        HandoffItem("i2", "escribir docs", "in_progress"),
        HandoffItem("i3", "revisar", "blocked"),
        HandoffItem("i4", "publicar", "todo"),
    )
    return build_handoff("run-1", "implementar specs", items, "terminar docs", notes="nota inicial")


def test_build_handoff_and_validate() -> None:
    """El handoff se construye con digest de 64 hex y valida."""
    state = _sample()
    assert state.schema_version == SCHEMA_VERSION
    assert len(state.context_digest) == 64
    assert validate_handoff(state) == []
    with pytest.raises(ValueError):
        build_handoff("", "obj", (), "next")
    with pytest.raises(ValueError):
        build_handoff("r", "obj", (HandoffItem("x", "t", "done"),), "next")


def test_validation_catches_damage() -> None:
    """Detecta schema, ids duplicados, estado inválido y digest alterado."""
    state = _sample()
    assert validate_handoff(replace(state, schema_version=99))
    assert validate_handoff(replace(state, objective=""))
    assert validate_handoff(replace(state, next_action=""))
    dup = (*state.items, HandoffItem("i1", "otro", "todo"))
    assert validate_handoff(replace(state, items=dup))
    bad_status = (HandoffItem("i1", "t", "otro"),)  # type: ignore[arg-type]
    assert validate_handoff(replace(state, items=bad_status))
    assert validate_handoff(replace(state, context_digest="0" * 64))


def test_advance_updates_item_and_digest() -> None:
    """Avanzar un ítem incrementa iteración y cambia el digest."""
    state = _sample()
    pending = HandoffState(
        schema_version=state.schema_version,
        run_id=state.run_id,
        objective=state.objective,
        iteration=1,
        items=state.items,
        next_action="siguiente",
        notes=state.notes,
        context_digest=state.context_digest,
    )
    updated = advance_handoff(_sample(), "i2", "done", evidence="docs revisadas", next_action="revisar")
    assert updated.items[1].status == "done"
    assert updated.items[1].evidence == "docs revisadas"
    assert updated.iteration == state.iteration + 1
    assert updated.next_action == "revisar"
    assert updated.context_digest != state.context_digest
    assert validate_handoff(updated) == []
    assert pending.iteration == 1
    kept = advance_handoff(_sample(), "i1", "done")
    assert kept.items[0].evidence == "pytest -q: 4 passed"
    with pytest.raises(ValueError):
        advance_handoff(state, "nope", "done")
    with pytest.raises(ValueError):
        advance_handoff(state, "i2", "bad")  # type: ignore[arg-type]


def test_roundtrip_json(tmp_path: Path) -> None:
    """write/load hacen round-trip y rechazan archivos inválidos."""
    state = _sample()
    path = write_handoff(state, tmp_path / "handoff.json")
    assert load_handoff(path) == state
    bad = tmp_path / "bad.json"
    bad.write_text("{no-json}", encoding="utf-8")
    with pytest.raises(ValueError):
        load_handoff(bad)
    tampered = tmp_path / "tampered.json"
    data = path.read_text(encoding="utf-8").replace(state.run_id, "run-2")
    tampered.write_text(data, encoding="utf-8")
    with pytest.raises(ValueError):
        load_handoff(tampered)
    with pytest.raises(ValueError):
        load_handoff(tmp_path / "missing.json")


def test_compact_handoff_budget() -> None:
    """El resumen respeta max_chars y conserva siguiente acción/bloqueados."""
    state = replace(_sample(), notes="x" * 500)
    text = compact_handoff(state, max_chars=200)
    assert len(text) <= 200
    assert "siguiente: terminar docs" in text
    assert "i3: revisar" in text
    assert "run=run-1" in text
    short = compact_handoff(replace(state, notes=""), max_chars=80)
    assert len(short) <= 80
    tiny = compact_handoff(state, max_chars=80)
    assert len(tiny) <= 80
    with pytest.raises(ValueError):
        compact_handoff(state, max_chars=79)


__all__ = []
