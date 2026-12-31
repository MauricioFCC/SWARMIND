"""Tests del sandbox de capacidades por tarea (spec harness-evidence-suite, SP-04)."""

from __future__ import annotations

from pathlib import Path

import pytest

from harness.orchestrator.capability_sandbox import (
    Action,
    CapabilitySandbox,
    TaskCapabilities,
)


def _caps() -> TaskCapabilities:
    """Capacidades de prueba acotadas a ``workspace``."""
    return TaskCapabilities(
        read_paths=("workspace",),
        write_paths=("workspace/out",),
        allowed_commands=("pytest", "python"),
        allowed_env=("PATH",),
        network=False,
    )


def test_read_and_write_within_capabilities(tmp_path: Path) -> None:
    """Lectura/escritura dentro de las raíces declaradas se permite."""
    sandbox = CapabilitySandbox(_caps(), root=tmp_path)
    assert sandbox.check(Action("read", "workspace/a.txt")).allowed
    assert sandbox.check(Action("write", "workspace/out/b.txt")).allowed
    assert sandbox.check(Action("write", "workspace/out/sub/c.txt")).allowed


def test_path_traversal_and_outside_denied(tmp_path: Path) -> None:
    """``..`` y rutas externas se deniegan."""
    sandbox = CapabilitySandbox(_caps(), root=tmp_path)
    assert not sandbox.check(Action("read", "workspace/../secret.txt")).allowed
    assert not sandbox.check(Action("write", "workspace/a.txt")).allowed
    assert not sandbox.check(Action("read", str(tmp_path.parent / "outside.txt"))).allowed
    assert not sandbox.check(Action("read", "")).allowed


def test_exec_allowlist_and_shell_meta(tmp_path: Path) -> None:
    """Solo comandos permitidos y sin metacaracteres."""
    sandbox = CapabilitySandbox(_caps(), root=tmp_path)
    assert sandbox.check(Action("exec", "pytest -q")).allowed
    assert sandbox.check(Action("exec", "python script.py")).allowed
    assert not sandbox.check(Action("exec", "rm -rf workspace")).allowed
    assert not sandbox.check(Action("exec", "pytest -q; rm -rf workspace")).allowed
    assert not sandbox.check(Action("exec", "pytest | cat")).allowed
    assert not sandbox.check(Action("exec", "")).allowed


def test_network_and_env_policies(tmp_path: Path) -> None:
    """Red denegada por defecto; env solo variables listadas."""
    sandbox = CapabilitySandbox(_caps(), root=tmp_path)
    assert not sandbox.check(Action("network", "example.com")).allowed
    assert sandbox.check(Action("env", "PATH")).allowed
    assert not sandbox.check(Action("env", "SECRET_KEY")).allowed
    open_caps = TaskCapabilities(network=True)
    open_sandbox = CapabilitySandbox(open_caps, root=tmp_path)
    assert open_sandbox.check(Action("network", "example.com")).allowed
    assert not open_sandbox.check(Action("network", "")).allowed


def test_enforce_audit_and_invalid_action(tmp_path: Path) -> None:
    """enforce lanza PermissionError y el journal audita cada decisión."""
    sandbox = CapabilitySandbox(_caps(), root=tmp_path)
    sandbox.enforce(Action("read", "workspace/ok.txt"))
    with pytest.raises(PermissionError):
        sandbox.enforce(Action("read", "../no.txt"))
    assert len(sandbox.audit_log) == 2
    assert sandbox.audit_log[0].allowed
    assert not sandbox.audit_log[1].allowed
    assert "WHAT:" in sandbox.audit_log[1].reason
    weird = Action("other", "x")  # type: ignore[arg-type]
    assert not sandbox.check(weird).allowed


def test_task_capabilities_validation() -> None:
    """max_runtime_s debe ser positivo."""
    with pytest.raises(ValueError):
        TaskCapabilities(max_runtime_s=0)
    with pytest.raises(ValueError):
        TaskCapabilities(max_runtime_s=-1)


__all__ = []
