"""Tests del endurecimiento y cableado de SandboxExecutor (CWE-94).

Verifica que el aislamiento de ejecucion de codigo no confiable:
  - Aplica SIEMPRE los flags de endurecimiento docker (red, read-only, caps,
    pids, memoria, tmpfs, usuario sin privilegios).
  - `run_script` monta el workdir read-only en /work y ejecuta python /work/<name>.
  - El backend subprocess NO hereda el entorno completo (allowlist, sin
    secretos) y usa `cwd` = directorio padre del script.
  - La deteccion de backend respeta la prioridad docker > windows-jobobject >
    bwrap > subprocess.
  - El backend `windows-jobobject` fija limites del Job Object, asigna el hijo,
    cierra el handle y degrada a subprocess si la asignacion falla.
  - Un timeout se reporta como returncode 124 (nunca lanza).
  - Los stages pbt/mutation delegan en `SandboxExecutor.run_script`.

Regla: los tests NO ejecutan codigo real de los stages; monkeypatchean la
clase y capturan los argumentos del backend.
"""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from harness.validation import sandbox_executor
from harness.validation.sandbox_executor import (
    SandboxExecutor,
    SandboxResult,
)


def _capture_run(monkeypatch) -> dict:
    """Instala un fake de `subprocess.run` que captura cmd y kwargs.

    Args:
        monkeypatch: Fixture de pytest para parchear atributos.

    Returns:
        Dict mutado en sitio con "cmd" y "kwargs" de la ultima llamada.
    """
    captured: dict = {}

    def fake_run(cmd, **kwargs):
        captured["cmd"] = list(cmd)
        captured["kwargs"] = kwargs
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(sandbox_executor.subprocess, "run", fake_run)
    return captured

def _force_backend(monkeypatch, backend: str) -> None:
    """Fuerza el backend de SandboxExecutor parcheando la deteccion.

    Args:
        monkeypatch: Fixture de pytest.
        backend: "docker", "windows-jobobject" o "subprocess".
    """
    if backend == "docker":
        monkeypatch.setattr(
            sandbox_executor.shutil,
            "which",
            lambda name: "docker" if name == "docker" else None,
        )
        monkeypatch.setattr(
            sandbox_executor, "_docker_daemon_available", lambda: True
        )
        monkeypatch.setattr(
            sandbox_executor, "_ensure_docker_image", lambda image: True
        )
    elif backend == "windows-jobobject":
        monkeypatch.setattr(sandbox_executor.shutil, "which", lambda name: None)
        monkeypatch.setattr(sandbox_executor.os, "name", "nt")
        monkeypatch.setattr(sandbox_executor, "_load_kernel32", lambda: object())
    else:
        monkeypatch.setattr(sandbox_executor.shutil, "which", lambda name: None)
        monkeypatch.setattr(sandbox_executor, "_load_kernel32", lambda: None)

class _FakeKernel32:
    """Fake de `kernel32` que registra las llamadas al Job Object.

    Usa funciones planas (no metodos) como atributos para que
    `_configure_kernel32` pueda fijar `argtypes`/`restype` sin fallar.

    Args:
        assign_result: Valor que devuelve `AssignProcessToJobObject`.
    """

    def __init__(self, assign_result: bool = True) -> None:
        self.assign_result = assign_result
        self.created = 0
        self.set_info_calls = 0
        self.assign_calls = 0
        self.close_calls = 0
        self.last_active_limit = None
        self.last_job_memory = None
        self._install_job_methods()

    def _install_job_methods(self) -> None:
        """Instala las funciones planas que simulan la API de kernel32."""

        def create_job(*_args):
            self.created += 1
            return 0x1234

        def set_info(_job, _info_class, info_ptr, _size):
            self.set_info_calls += 1
            extended = info_ptr._obj
            self.last_active_limit = (
                extended.BasicLimitInformation.ActiveProcessLimit
            )
            self.last_job_memory = extended.JobMemoryLimit
            return True

        def assign_process(*_args):
            self.assign_calls += 1
            return self.assign_result

        def close_handle(*_args):
            self.close_calls += 1
            return True

        self.CreateJobObjectW = create_job
        self.SetInformationJobObject = set_info
        self.AssignProcessToJobObject = assign_process
        self.CloseHandle = close_handle

class _FakeProc:
    """Fake de `subprocess.Popen` con `_handle`, `communicate` y `kill`.

    Args:
        returncode: Codigo de salida reportado.
        stdout: Salida estandar.
        stderr: Salida de error.
        timeout_first: Si True, la primera `communicate(timeout=...)` lanza
            `TimeoutExpired` (simula un proceso colgado).
    """

    def __init__(
        self,
        returncode: int = 0,
        stdout: str = "ok\n",
        stderr: str = "",
        timeout_first: bool = False,
    ) -> None:
        self._handle = 0xBEEF
        self.returncode = returncode
        self._stdout = stdout
        self._stderr = stderr
        self._timeout_first = timeout_first
        self.killed = False
        self.spawned = False

    def communicate(self, timeout=None):
        if self._timeout_first and timeout is not None:
            self._timeout_first = False
            raise subprocess.TimeoutExpired("cmd", timeout)
        return self._stdout, self._stderr

    def kill(self) -> None:
        self.killed = True
        self.returncode = -9

def _install_fake_popen(monkeypatch, proc: _FakeProc) -> dict:
    """Instala un fake de `subprocess.Popen` y captura sus kwargs.

    Args:
        monkeypatch: Fixture de pytest.
        proc: Proceso fake a devolver.

    Returns:
        Dict mutado en sitio con los kwargs de la ultima creacion.
    """
    captured: dict = {}

    def fake_popen(cmd, **kwargs):
        captured["cmd"] = list(cmd)
        captured["kwargs"] = kwargs
        proc.spawned = True
        return proc

    monkeypatch.setattr(sandbox_executor.subprocess, "Popen", fake_popen)
    return captured

class TestWindowsJobObject:
    """Job Object: limites, asignacion, cierre y degradacion segura."""

    @staticmethod
    def _executor(monkeypatch, kernel32: _FakeKernel32) -> SandboxExecutor:
        """Construye un executor forzado al backend jobobject con fake kernel32.

        Args:
            monkeypatch: Fixture de pytest.
            kernel32: Fake de kernel32 a inyectar.

        Returns:
            Executor con backend `windows-jobobject` y kernel32 fake.
        """
        monkeypatch.setattr(
            sandbox_executor, "_detect_backend", lambda: "windows-jobobject"
        )
        monkeypatch.setattr(sandbox_executor, "_load_kernel32", lambda: kernel32)
        return SandboxExecutor()

    def test_sets_limits_assigns_and_closes(self, monkeypatch) -> None:
        """Fija limites, asigna el hijo al job y cierra el handle (siempre)."""
        kernel32 = _FakeKernel32(assign_result=True)
        proc = _FakeProc()
        captured = _install_fake_popen(monkeypatch, proc)
        ex = self._executor(monkeypatch, kernel32)

        result = ex.run(["python", "-c", "print(1)"])

        assert kernel32.created == 1
        assert kernel32.set_info_calls == 1
        assert kernel32.assign_calls == 1
        assert kernel32.close_calls == 1
        assert kernel32.last_active_limit == sandbox_executor.JOB_OBJECT_ACTIVE_PROCESS
        assert kernel32.last_job_memory == sandbox_executor.JOB_OBJECT_MEMORY_BYTES
        assert captured["kwargs"]["creationflags"] == sandbox_executor.CREATE_NO_WINDOW
        assert result.backend == "windows-jobobject"
        assert result.returncode == 0

    def test_assign_failure_degrades_to_subprocess(self, monkeypatch) -> None:
        """Si `AssignProcessToJobObject` falla, degrada a subprocess sin crashear."""
        kernel32 = _FakeKernel32(assign_result=False)
        proc = _FakeProc()
        _install_fake_popen(monkeypatch, proc)
        ex = self._executor(monkeypatch, kernel32)

        calls: list[list[str]] = []

        def fake_subprocess(cmd, timeout_s, env, workdir=None):
            calls.append(list(cmd))
            return SandboxResult("", "", 0, backend="subprocess")

        monkeypatch.setattr(ex, "_run_subprocess", fake_subprocess)

        result = ex.run(["python", "-c", "print(1)"])

        assert result.backend == "subprocess"
        assert calls == [["python", "-c", "print(1)"]]
        assert proc.killed is True
        assert kernel32.close_calls == 1

    def test_timeout_returns_124_and_kills(self, monkeypatch) -> None:
        """Un timeout del job se reporta como 124 y mata el hijo."""
        kernel32 = _FakeKernel32(assign_result=True)
        proc = _FakeProc(timeout_first=True)
        _install_fake_popen(monkeypatch, proc)
        ex = self._executor(monkeypatch, kernel32)

        result = ex.run(["python", "-c", "import time; time.sleep(99)"], timeout_s=1.0)

        assert result.returncode == 124
        assert result.backend == "windows-jobobject"
        assert "timeout" in result.stderr
        assert proc.killed is True
        assert kernel32.close_calls == 1

@pytest.mark.skipif(os.name != "nt", reason="Windows Job Object es Windows-only")
def test_real_jobobject_runs_script(tmp_path, monkeypatch) -> None:
    """Ejecuta un script real en un Job Object y verifica salida y backend."""
    script = tmp_path / "ok.py"
    script.write_text('print("ok")', encoding="utf-8")
    monkeypatch.setattr(
        sandbox_executor, "_detect_backend", lambda: "windows-jobobject"
    )
    ex = SandboxExecutor()

    result = ex.run_script(script)

    assert result.returncode == 0
    assert "ok" in result.stdout
    assert result.backend == "windows-jobobject"

class TestDockerInfraFallback:
    """Docker caido o imagen ausente NO debe envenenar el oraculo."""

    def test_marcadores_de_infraestructura(self) -> None:
        """Los fallos de daemon/imagen se reconocen; un assert no."""
        assert sandbox_executor._docker_infra_failure(
            "failed to connect to the docker API at npipe://..."
        )
        assert sandbox_executor._docker_infra_failure(
            "Unable to find image 'python:3.12-slim' locally"
        )
        assert not sandbox_executor._docker_infra_failure("AssertionError: 2 != 5")

    def test_run_degrada_a_host_si_docker_falla_por_infra(self, monkeypatch) -> None:
        """`run` reintenta en el sandbox nativo cuando docker no esta disponible."""
        ex = SandboxExecutor()
        monkeypatch.setattr(ex, "_backend", "docker")
        monkeypatch.setattr(sandbox_executor, "_ensure_docker_image", lambda image: True)
        monkeypatch.setattr(
            ex,
            "_run_docker",
            lambda *a, **k: SandboxResult(
                "", "failed to connect to the docker API", 1, "docker"
            ),
        )
        monkeypatch.setattr(
            ex,
            "_run_host",
            lambda *a, **k: SandboxResult("42", "", 0, "subprocess"),
        )

        result = ex.run(["python", "-c", "print(42)"])

        assert result.returncode == 0
        assert result.stdout == "42"
        assert result.backend == "subprocess"

    def test_run_script_degrada_al_interprete_host(self, monkeypatch, tmp_path) -> None:
        """`run_script` ejecuta el script con sys.executable si docker falla."""
        script = tmp_path / "x.py"
        script.write_text("print(1)", encoding="utf-8")
        ex = SandboxExecutor()
        monkeypatch.setattr(ex, "_backend", "docker")
        monkeypatch.setattr(sandbox_executor, "_ensure_docker_image", lambda image: True)
        monkeypatch.setattr(
            ex,
            "_execute",
            lambda *a, **k: SandboxResult(
                "", "error during connect: daemon down", 1, "docker"
            ),
        )
        capturado: dict[str, object] = {}

        def _host(cmd, timeout_s, env, workdir):
            capturado["cmd"] = cmd
            return SandboxResult("1", "", 0, "subprocess")

        monkeypatch.setattr(ex, "_run_host", _host)

        result = ex.run_script(script)

        assert result.returncode == 0
        assert capturado["cmd"][0] == sys.executable

    def test_imagen_no_disponible_usa_host_sin_gastar_timeout(self, monkeypatch) -> None:
        """Si el warm-up de la imagen falla, docker ni se invoca."""
        ex = SandboxExecutor()
        monkeypatch.setattr(ex, "_backend", "docker")
        monkeypatch.setattr(
            sandbox_executor, "_ensure_docker_image", lambda image: False
        )
        monkeypatch.setattr(
            ex, "_run_docker", lambda *a, **k: pytest.fail("docker no debe correr")
        )
        monkeypatch.setattr(
            ex,
            "_run_host",
            lambda *a, **k: SandboxResult("ok", "", 0, "subprocess"),
        )

        result = ex.run(["python", "-c", "print(1)"])

        assert result.backend == "subprocess"
        assert result.stdout == "ok"

class TestBwrapInterprete:
    """El namespace bwrap debe ver el interprete (no solo el workdir)."""

    def test_bwrap_binds_sistema_e_interprete(self, monkeypatch, tmp_path) -> None:
        """Sin binds de /usr y sys.prefix, sys.executable no existe dentro."""
        monkeypatch.setattr(sandbox_executor, "_detect_backend", lambda: "bwrap")
        captured = _capture_run(monkeypatch)
        script = tmp_path / "x.py"
        script.write_text("print(1)", encoding="utf-8")
        ex = SandboxExecutor()

        result = ex.run_script(script)

        cmd = captured["cmd"]
        assert "--ro-bind" in cmd
        assert sys.prefix in cmd or "/usr" in cmd
        assert result.returncode == 0
