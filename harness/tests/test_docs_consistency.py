"""Tests del gate de consistencia de docs (spec docs-ssot-drift, SP-09).

Contrato:
  - el repo real pasa (exit 0) y `harness/README.md` no tiene claims legacy;
  - un README con conteo distinto al real produce incidencia;
  - claims legacy (LanceDB / 21 agentes / 19 skills / Python 3.10) → incidencia;
  - `xtask` declara el gate `docs-consistency`.

Mutante: quitar la comprobación de conteo de agentes rompe AC-DD2.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "check_docs_consistency.py"
XTASK = ROOT / "scripts" / "xtask.py"


def _load():
    """Carga el script como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("docs_consistency_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fake_repo(tmp_path: Path, *, readme_agents: int = 2, legacy: str = "") -> Path:
    """Crea un repo mínimo con conteos reales 2 agentes / 1 skill.

    Args:
        tmp_path: Directorio temporal.
        readme_agents: Número que declara el README.
        legacy: Texto extra para `harness/README.md`.

    Returns:
        Raíz del repo falso.
    """
    (tmp_path / ".opencode" / "agents").mkdir(parents=True)
    (tmp_path / ".opencode" / "skills" / "s1").mkdir(parents=True)
    for name in ("a", "b"):
        (tmp_path / ".opencode" / "agents" / f"{name}.md").write_text("---\nname: x\n---\n", encoding="utf-8")
    (tmp_path / ".opencode" / "agents" / "a.agent.min.md").write_text("hidden", encoding="utf-8")
    (tmp_path / ".opencode" / "skills" / "s1" / "SKILL.md").write_text("---\nname: s1\n---\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nrequires-python = ">=3.12"\nversion = "1.0.0"\n', encoding="utf-8"
    )
    (tmp_path / "README.md").write_text(f"Python 3.12+; {readme_agents} agents; 1 skills\n", encoding="utf-8")
    (tmp_path / "harness").mkdir()
    (tmp_path / "harness" / "README.md").write_text(f"# Harness\n\nMemoria en RuscaDB.\n{legacy}\n", encoding="utf-8")
    return tmp_path


def test_real_repo_passes() -> None:
    """AC-DD1: el repo pasa y harness/README.md es corto y veraz."""
    module = _load()
    assert module.check(ROOT) == []
    harness_readme = (ROOT / "harness" / "README.md").read_text(encoding="utf-8")
    assert len(harness_readme.splitlines()) <= 120
    for legacy in ("LanceDB", "21 agentes", "19 skills", "Python 3.10"):
        assert legacy not in harness_readme


def test_wrong_agent_count_detected(tmp_path: Path) -> None:
    """AC-DD2: README con conteo distinto al real → incidencia."""
    repo = _fake_repo(tmp_path, readme_agents=3)
    issues = _load().check(repo)
    assert any("agents" in item for item in issues), issues


def test_legacy_claims_detected(tmp_path: Path) -> None:
    """AC-DD3: claims legacy en harness/README.md → incidencia."""
    repo = _fake_repo(tmp_path, legacy="LanceDB obligatorio; 21 agentes; 19 skills; Python 3.10")
    issues = _load().check(repo)
    joined = " ".join(issues)
    for token in ("LanceDB", "21 agentes", "19 skills", "Python 3.10"):
        assert token in joined, (token, issues)


def test_legacy_claims_in_public_hubs_detected(tmp_path: Path) -> None:
    """Claims viejos en hubs publicos tambien producen incidencia."""
    repo = _fake_repo(tmp_path)
    hubs = repo / "docs"
    hubs.mkdir()
    (hubs / "README.md").write_text(
        "49 skills; 7.7k tests; v4.1.0; Python 3.10; LanceDB\n", encoding="utf-8"
    )
    issues = _load().check(repo)
    joined = " ".join(issues)
    for token in ("49 skills", "7.7k", "v4.1.0", "Python 3.10", "LanceDB"):
        assert token in joined, (token, issues)


def test_legacy_claims_in_agents_md_detected(tmp_path: Path) -> None:
    """AGENTS.md es doctrina que leen los agentes: conteos viejos son drift."""
    repo = _fake_repo(tmp_path)
    (repo / "AGENTS.md").write_text("Skills: 49 skills; tests ~7.7k\n", encoding="utf-8")
    joined = " ".join(_load().check(repo))
    assert "AGENTS.md contiene claim legacy: 49 skills" in joined, joined
    assert "AGENTS.md contiene claim legacy: 7.7k" in joined, joined


def test_cli_exit_codes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Exit 0 limpio, 1 con drift, 2 sin archivos."""
    module = _load()
    clean = _fake_repo(tmp_path / "ok")
    assert module.main(["--root", str(clean)]) == 0

    dirty = _fake_repo(tmp_path / "bad", readme_agents=9)
    assert module.main(["--root", str(dirty)]) == 1
    assert module.main(["--root", str(tmp_path / "nope")]) == 2


def test_xtask_declares_gate() -> None:
    """AC-DD4: xtask declara el gate docs-consistency."""
    assert "docs-consistency" in XTASK.read_text(encoding="utf-8")
