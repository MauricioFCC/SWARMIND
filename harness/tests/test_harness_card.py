"""Tests del Harness Card (spec harness-card, SP-01).

Contrato:
  - 8 componentes en 3 bandas y card_id determinista (sha256);
  - skills_digest cambia si cambia una skill;
  - add_mutation conserva card_id y añade journal;
  - verify_card detecta schema/componentes/bandas/tipos inválidos;
  - round-trip JSON y CLI 0/1/2.

Mutantes: no incluir una banda o ignorar mutations rompe los tests.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.observability.harness_card import (
    BANDS,
    COMPONENTS,
    add_mutation,
    build_card,
    compute_card_id,
    load_card,
    verify_card,
    write_card,
)

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "harness_card.py"


def _load_cli():
    """Carga el CLI como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("harness_card_cli_test", CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fake_root(tmp_path: Path, *, skill_text: str = "skill A") -> Path:
    """Crea un repo mínimo con dos skills.

    Args:
        tmp_path: Directorio temporal.
        skill_text: Contenido de una skill (para mutar el digest).

    Returns:
        Raíz del repo.
    """
    for name, text in (("s1", skill_text), ("s2", "skill B")):
        path = tmp_path / ".opencode" / "skills" / name
        path.mkdir(parents=True)
        (path / "SKILL.md").write_text(text, encoding="utf-8")
    return tmp_path


def test_build_card_components_and_bands(tmp_path: Path) -> None:
    """AC-HC1: 8 componentes, 3 bandas, card_id de 64 hex."""
    card = build_card("modelo-x", root=_fake_root(tmp_path))
    assert len(card.components) == 8
    assert len(COMPONENTS) == 8
    assert {item.band for item in card.components} == set(BANDS)
    assert len(card.card_id) == 64
    assert card.card_id == compute_card_id(card)


def test_card_id_is_deterministic(tmp_path: Path) -> None:
    """AC-HC1: mismas entradas → mismo card_id."""
    root = _fake_root(tmp_path)
    first = build_card("m", root=root, repo_commit="abc", harness_version="1.0")
    second = build_card("m", root=root, repo_commit="abc", harness_version="1.0")
    assert first.card_id == second.card_id


def test_skills_digest_changes_with_skill(tmp_path: Path) -> None:
    """AC-HC2: editar una skill cambia el digest."""
    a = build_card("m", root=_fake_root(tmp_path / "a", skill_text="v1"))
    b = build_card("m", root=_fake_root(tmp_path / "b", skill_text="v2"))
    assert a.skills_digest != b.skills_digest
    assert len(a.skills_digest) == 64


def test_add_mutation_keeps_card_id(tmp_path: Path) -> None:
    """AC-HC3: la mutación entra en el journal sin cambiar la identidad."""
    card = build_card("m", root=_fake_root(tmp_path))
    mutated = add_mutation(card, "skill:s1", "a" * 64, "b" * 64)
    assert mutated.card_id == card.card_id
    assert len(mutated.mutations) == 1
    assert mutated.mutations[0].target == "skill:s1"
    assert mutated.mutations[0].before_sha == "a" * 64


def test_verify_detects_problems(tmp_path: Path) -> None:
    """AC-HC4: schema, componentes, banda y tipos."""
    card = build_card("m", root=_fake_root(tmp_path))
    data = card.to_dict()
    assert verify_card(data) == []

    bad_schema = {**data, "schema_version": 99}
    assert verify_card(bad_schema)

    fewer = {**data, "components": data["components"][:-1]}
    assert verify_card(fewer)

    bad_band = {**data, "components": [dict(data["components"][0], band="otra")]}
    assert verify_card(bad_band)

    bad_mutation = {**data, "mutations": [{"target": "x"}]}
    assert verify_card(bad_mutation)


def test_roundtrip_and_context_free(tmp_path: Path) -> None:
    """AC-HC5/6: round-trip JSON y sin rutas personales."""
    card = build_card("modelo", root=_fake_root(tmp_path))
    path = write_card(card, tmp_path / "HARNESS.json")
    reloaded = load_card(path)
    assert reloaded == card
    assert verify_card(json.loads(path.read_text(encoding="utf-8"))) == []
    raw = path.read_text(encoding="utf-8")
    for forbidden in ("C:\\\\", "/home/", "USUARIO"):
        assert forbidden not in raw


def test_cli_write_and_verify(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """AC-HC5: CLI escribe, verifica y falla con archivo inválido."""
    module = _load_cli()
    out = tmp_path / "HARNESS.json"
    monkeypatch.setattr(sys, "argv", ["harness_card.py", "--model", "m", "--out", str(out)])
    assert module.main() == 0
    assert out.is_file()

    monkeypatch.setattr(sys, "argv", ["harness_card.py", "--verify", str(out)])
    assert module.main() == 0

    bad = tmp_path / "bad.json"
    bad.write_text('{"schema_version": 1}', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["harness_card.py", "--verify", str(bad)])
    assert module.main() == 1

    monkeypatch.setattr(sys, "argv", ["harness_card.py", "--verify", str(tmp_path / "no.json")])
    assert module.main() == 2


@given(st.text(min_size=1, max_size=30).filter(lambda s: s.strip()))
def test_p1_card_id_stable(model: str) -> None:
    """P1: el card_id es estable para cualquier modelo."""
    root = Path(tempfile.mkdtemp())
    card = build_card(model, root=root, repo_commit="abc", harness_version="1.0")
    again = build_card(model, root=root, repo_commit="abc", harness_version="1.0")
    assert card.card_id == again.card_id
