"""Tests de consolidación offline de memoria (spec harness-evidence-suite, SP-11)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.evolve_loop.sleep_time import (
    MemoryEntry,
    SleepPolicy,
    consolidate,
    dedupe_entries,
    playbook_block,
)


def test_dedupe_merges_similar_entries() -> None:
    """Recuerdos con Jaccard >= umbral se fusionan sumando usos y tags."""
    first = MemoryEntry("e1", "alpha beta gamma delta", utility=1.0, uses=1, tags=("a",))
    second = MemoryEntry("e2", "alpha beta gamma delta epsilon", utility=2.0, uses=3, tags=("b",))
    merged, count = dedupe_entries([first, second], 0.8)
    assert count == 1
    assert len(merged) == 1
    assert merged[0].entry_id == "e1"
    assert merged[0].text == second.text
    assert merged[0].utility == pytest.approx(2.0)
    assert merged[0].uses == 4
    assert merged[0].tags == ("a", "b")
    distinct, none = dedupe_entries([first, MemoryEntry("e3", "omega sigma", utility=1.0)], 0.8)
    assert len(distinct) == 2 and none == 0


def test_prune_low_utility_and_old_age() -> None:
    """Descarta baja utilidad y antigüedad excesiva."""
    entries = [
        MemoryEntry("good", "texto bueno", utility=0.5, age_days=1),
        MemoryEntry("low", "texto bajo", utility=0.01, age_days=1),
        MemoryEntry("old", "texto viejo", utility=1.0, age_days=200),
    ]
    report = consolidate(entries)
    assert [entry.entry_id for entry in report.kept] == ["good"]
    assert [entry.entry_id for entry in report.pruned] == ["low", "old"]


def test_budget_caps_entries_and_chars() -> None:
    """max_entries conserva las de mayor utilidad; max_chars acota tamaño."""
    entries = [MemoryEntry(f"e{i}", f"t{i} " + "x" * 8, utility=float(i), uses=1, age_days=1) for i in range(1, 5)]
    policy = SleepPolicy(max_entries=2, min_utility=0.0, max_chars=1000)
    report = consolidate(entries, policy)
    assert [entry.entry_id for entry in report.kept] == ["e4", "e3"]
    assert sorted(entry.entry_id for entry in report.pruned) == ["e1", "e2"]
    assert report.chars_saved == len(entries[0].text) + len(entries[1].text)
    tight = SleepPolicy(max_entries=5, min_utility=0.0, max_chars=15)
    assert len(consolidate(entries, tight).kept) == 1


def test_playbook_block_respects_budget() -> None:
    """El bloque renderizado nunca excede max_chars."""
    report = consolidate([MemoryEntry(f"e{i}", "recuerdo largo " * 5, utility=1.0) for i in range(3)])
    block = playbook_block(report, max_chars=40)
    assert len(block) <= 40
    assert block.endswith("...")
    full = playbook_block(report, max_chars=2000)
    assert "[e0]" in full and len(full) <= 2000
    empty = consolidate([])
    assert playbook_block(empty) == ""
    with pytest.raises(ValueError):
        playbook_block(report, max_chars=19)


def test_invalid_entries_and_policy() -> None:
    """Valida entradas, política e ids duplicados."""
    with pytest.raises(ValueError):
        MemoryEntry("", "texto")
    with pytest.raises(ValueError):
        MemoryEntry("e1", "texto", utility=-1)
    with pytest.raises(ValueError):
        SleepPolicy(max_entries=0)
    with pytest.raises(ValueError):
        SleepPolicy(dedupe_jaccard=1.5)
    duplicate = [MemoryEntry("e1", "uno"), MemoryEntry("e1", "dos")]
    with pytest.raises(ValueError):
        consolidate(duplicate)


@given(
    st.lists(
        st.tuples(
            st.integers(min_value=0, max_value=10),
            st.sampled_from(["alpha beta", "alpha beta gamma", "delta epsilon"]),
        ),
        max_size=8,
    )
)
def test_property_consolidation_bounds(rows: list[tuple[int, str]]) -> None:
    """PBT: respeta max_entries/max_chars y no inventa entradas."""
    policy = SleepPolicy(max_entries=3, min_utility=0.0, max_chars=100)
    entries = [MemoryEntry(f"e{idx}", text, utility=float(util)) for idx, (util, text) in enumerate(rows)]
    report = consolidate(entries, policy)
    assert len(report.kept) <= policy.max_entries
    assert sum(len(entry.text) for entry in report.kept) <= policy.max_chars
    assert report.merged <= len(entries)


__all__ = []
