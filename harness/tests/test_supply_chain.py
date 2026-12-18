"""Tests de SBOM, manifiesto y attestation (spec harness-evidence-suite, SP-12)."""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import pytest

from harness.security.supply_chain import (
    attestation_digest,
    build_manifest,
    build_sbom,
    forbidden_binaries,
    hash_file,
    load_json,
    verify_manifest,
    verify_sbom,
    write_json,
)

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "supply_chain.py"


def _fake_repo(tmp_path: Path) -> Path:
    """Repo mínimo con pyproject, uv.lock y un archivo en pkg/."""
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.txt").write_text("hola\n", encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nversion = "1.2.3"\n'
        'dependencies = ["b>=1", "a>=2"]\n'
        '[project.optional-dependencies]\ndev = ["pytest>=8"]\n',
        encoding="utf-8",
    )
    (tmp_path / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "b"\nversion = "1.0"\n[[package]]\nname = "a"\nversion = "2.0"\n',
        encoding="utf-8",
    )
    return tmp_path


def _load_cli():
    """Carga el CLI como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("supply_chain_cli_test", CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_build_sbom_deterministic(tmp_path: Path) -> None:
    """SBOM con proyecto, dependencias declaradas y componentes lock ordenados."""
    repo = _fake_repo(tmp_path)
    sbom = build_sbom(repo)
    assert sbom == build_sbom(repo)
    assert sbom["schema_version"] == 1
    assert (sbom["project"], sbom["version"]) == ("demo", "1.2.3")
    assert sbom["declared_dependencies"] == ["a>=2", "b>=1", "pytest>=8"]
    assert [item["name"] for item in sbom["components"]] == ["a", "b"]
    assert verify_sbom(sbom) == []
    assert "generated" not in sbom


def test_sbom_invalid_and_missing_pyproject(tmp_path: Path) -> None:
    """Rechaza pyproject ausente y SBOM manipulado."""
    with pytest.raises(ValueError):
        build_sbom(tmp_path)
    sbom = build_sbom(_fake_repo(tmp_path))
    sbom["schema_version"] = 9
    sbom["components"] = [{"name": "x"}]
    errors = verify_sbom(sbom)
    assert any("schema_version" in error for error in errors)
    assert any("componente" in error for error in errors)


def test_hash_file_streaming_matches_hashlib(tmp_path: Path) -> None:
    """hash_file coincide con hashlib y soporta contenido vacío."""
    path = tmp_path / "data.bin"
    payload = b"abc123" * 50000
    path.write_bytes(payload)
    assert hash_file(path) == hashlib.sha256(payload).hexdigest()
    empty = tmp_path / "empty.bin"
    empty.write_bytes(b"")
    assert hash_file(empty) == hashlib.sha256(b"").hexdigest()


def test_manifest_and_verify_detects_changes(tmp_path: Path) -> None:
    """Manifiesto hashea el scope y detecta modificación/falta/digest."""
    repo = _fake_repo(tmp_path)
    manifest = build_manifest(repo, ["pkg"])
    assert manifest["scope"] == ["pkg"]
    files = manifest["files"]
    assert isinstance(files, dict)
    assert set(files) == {"pkg/a.txt"}
    assert len(str(manifest["digest"])) == 64
    assert verify_manifest(repo, manifest) == []
    (repo / "pkg" / "a.txt").write_text("cambio\n", encoding="utf-8")
    assert verify_manifest(repo, manifest) == ["modificado: pkg/a.txt"]
    (repo / "pkg" / "a.txt").unlink()
    assert verify_manifest(repo, manifest) == ["faltante: pkg/a.txt"]
    tampered = {**manifest, "digest": "0" * 64}
    assert "digest del manifiesto alterado" in verify_manifest(repo, tampered)


def test_manifest_rejects_unsafe_paths_and_bad_scope(tmp_path: Path) -> None:
    """Rechaza rutas con traversal, scope vacío o inexistente."""
    repo = _fake_repo(tmp_path)
    manifest = build_manifest(repo, ["pkg"])
    files = dict(manifest["files"])  # type: ignore[arg-type]
    files["../evil.txt"] = {"sha256": "0" * 64, "size": 0}
    bad = {**manifest, "files": files, "digest": attestation_digest(files)}
    assert "entrada invalida: '../evil.txt'" in verify_manifest(repo, bad)
    with pytest.raises(ValueError):
        build_manifest(repo, [])
    with pytest.raises(ValueError):
        build_manifest(repo, ["no-existe"])
    with pytest.raises(ValueError):
        build_manifest(repo, ["../fuera"])


def test_forbidden_binaries_skips_ignored_dirs(tmp_path: Path) -> None:
    """Detecta .dll/.so y ignora .venv/__pycache__."""
    repo = _fake_repo(tmp_path)
    (repo / "pkg" / "tool.dll").write_bytes(b"")
    (repo / "pkg" / "lib.so").write_bytes(b"")
    (repo / ".venv").mkdir()
    (repo / ".venv" / "skip.dll").write_bytes(b"")
    (repo / "pkg" / "__pycache__").mkdir()
    (repo / "pkg" / "__pycache__" / "skip.pyd").write_bytes(b"")
    assert forbidden_binaries(repo) == ("pkg/lib.so", "pkg/tool.dll")


def test_json_helpers_roundtrip_and_errors(tmp_path: Path) -> None:
    """write_json/load_json hacen round-trip y fallan con JSON inválido."""
    path = write_json({"b": 1, "a": 2}, tmp_path / "sub" / "x.json")
    assert load_json(path) == {"b": 1, "a": 2}
    bad = tmp_path / "bad.json"
    bad.write_text("{no-json}", encoding="utf-8")
    with pytest.raises(ValueError):
        load_json(bad)
    arr = tmp_path / "arr.json"
    arr.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(TypeError):
        load_json(arr)


def test_cli_sbom_manifest_verify(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """CLI: SBOM, manifiesto y verificación con exit 0/1/2."""
    repo = _fake_repo(tmp_path)
    module = _load_cli()
    sbom_out = tmp_path / "sbom.json"
    assert module.main(["--root", str(repo), "--sbom", str(sbom_out)]) == 0
    assert verify_sbom(load_json(sbom_out)) == []
    manifest = tmp_path / "manifest.json"
    assert module.main(["--root", str(repo), "--manifest", str(manifest), "--path", "pkg"]) == 0
    assert module.main(["--root", str(repo), "--verify", str(manifest)]) == 0
    (repo / "pkg" / "a.txt").write_text("otro\n", encoding="utf-8")
    assert module.main(["--root", str(repo), "--verify", str(manifest), "--json"]) == 1
    assert module.main(["--root", str(tmp_path / "nope"), "--verify", str(manifest)]) == 2
    assert capsys.readouterr().out


def test_cli_binaries_and_manifest_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """CLI: check-binaries y errores de manifiesto."""
    repo = _fake_repo(tmp_path)
    module = _load_cli()
    assert module.main(["--root", str(repo), "--check-binaries"]) == 0
    (repo / "pkg" / "x.dll").write_bytes(b"")
    assert module.main(["--root", str(repo), "--check-binaries", "--json"]) == 1
    assert module.main(["--root", str(repo), "--manifest", str(tmp_path / "m.json"), "--path", "no"]) == 2
    assert capsys.readouterr().out


__all__ = []
