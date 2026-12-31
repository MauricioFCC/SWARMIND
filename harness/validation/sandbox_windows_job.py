"""sandbox_windows_job.py — Backend Windows Job Object via ctypes/kernel32.

WHAT: Carga perezosa de kernel32, structs ctypes del Job Object, limites de
recursos/kill-tree, lanzamiento del hijo con env limpio y recoleccion de
resultado.
WHY: Aisla recursos y procesos en Windows sin Docker ni dependencias externas.
WHERE: Mixin de `SandboxExecutor` y helper `run_jobobject` invocado por la
fachada `sandbox_executor`.
"""

from __future__ import annotations

import logging
import os
import subprocess
from pathlib import Path
from typing import Any, ClassVar, cast

from harness.validation.sandbox_config import (
    BACKEND_JOB_OBJECT,
    CREATE_NO_WINDOW,
    JOB_OBJECT_ACTIVE_PROCESS,
    JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
    JOB_OBJECT_LIMIT_FLAGS,
    JOB_OBJECT_MEMORY_BYTES,
    SandboxResult,
    _timeout_result,
)
from harness.validation.sandbox_process import _build_safe_env

logger = logging.getLogger("harness.validation.sandbox_executor")

#: Cache del modulo kernel32 (None si no aplica/falla); `_KERNEL32_LOADED`
#: evita reintentar la carga en cada llamada.
_KERNEL32: Any = None
_KERNEL32_LOADED = False


def _load_kernel32() -> Any:
    """Carga `kernel32` de forma perezosa SOLO en Windows.

    Returns:
        DLL `kernel32` si `os.name == "nt"` y expone `CreateJobObjectW`;
        `None` en Linux/macOS o si la carga falla (nunca lanza).
    """
    global _KERNEL32, _KERNEL32_LOADED
    if _KERNEL32_LOADED:
        return _KERNEL32
    _KERNEL32_LOADED = True
    if os.name != "nt":
        return None
    try:
        import ctypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    except (OSError, AttributeError, ImportError):
        logger.warning("sandbox_executor: kernel32 no disponible; sin Job Object")
        return None
    if not hasattr(kernel32, "CreateJobObjectW"):
        logger.warning("sandbox_executor: kernel32 sin CreateJobObjectW")
        return None
    _KERNEL32 = kernel32
    return kernel32


#: Cache de las structs ctypes del Job Object (definidas perezosamente).
_JOB_STRUCTS: dict[str, type] | None = None


def _define_io_counters(ctypes_module: Any) -> type:
    """Define la struct ctypes `IO_COUNTERS` del Job Object.

    Args:
        ctypes_module: Modulo `ctypes`.

    Returns:
        Clase `ctypes.Structure` con los contadores de I/O.
    """

    class _IO_COUNTERS(ctypes_module.Structure):  # type: ignore[misc]
        """Contadores de I/O del job (`IO_COUNTERS`)."""

        _fields_: ClassVar[list[tuple[str, object]]] = [
            ("ReadOperationCount", ctypes_module.c_ulonglong),
            ("WriteOperationCount", ctypes_module.c_ulonglong),
            ("OtherOperationCount", ctypes_module.c_ulonglong),
            ("ReadTransferCount", ctypes_module.c_ulonglong),
            ("WriteTransferCount", ctypes_module.c_ulonglong),
            ("OtherTransferCount", ctypes_module.c_ulonglong),
        ]

    return _IO_COUNTERS


def _define_basic_limit(ctypes_module: Any, wintypes: Any) -> type:
    """Define la struct ctypes `JOBOBJECT_BASIC_LIMIT_INFORMATION`.

    Args:
        ctypes_module: Modulo `ctypes`.
        wintypes: Modulo `ctypes.wintypes`.

    Returns:
        Clase `ctypes.Structure` con los limites basicos.
    """

    class _JOBOBJECT_BASIC_LIMIT_INFORMATION(ctypes_module.Structure):  # type: ignore[misc]
        """Limites basicos del job (`JOBOBJECT_BASIC_LIMIT_INFORMATION`)."""

        _fields_: ClassVar[list[tuple[str, object]]] = [
            ("PerProcessUserTimeLimit", ctypes_module.c_longlong),
            ("PerJobUserTimeLimit", ctypes_module.c_longlong),
            ("LimitFlags", wintypes.DWORD),
            ("MinimumWorkingSetSize", ctypes_module.c_size_t),
            ("MaximumWorkingSetSize", ctypes_module.c_size_t),
            ("ActiveProcessLimit", wintypes.DWORD),
            ("Affinity", ctypes_module.c_size_t),
            ("PriorityClass", wintypes.DWORD),
            ("SchedulingClass", wintypes.DWORD),
        ]

    return _JOBOBJECT_BASIC_LIMIT_INFORMATION


def _define_extended_limit(
    ctypes_module: Any, basic: type, io_counters: type
) -> type:
    """Define la struct ctypes `JOBOBJECT_EXTENDED_LIMIT_INFORMATION`.

    Args:
        ctypes_module: Modulo `ctypes`.
        basic: Struct `JOBOBJECT_BASIC_LIMIT_INFORMATION`.
        io_counters: Struct `IO_COUNTERS`.

    Returns:
        Clase `ctypes.Structure` con limites extendidos y contadores.
    """

    class _JOBOBJECT_EXTENDED_LIMIT_INFORMATION(ctypes_module.Structure):  # type: ignore[misc]
        """Limites extendidos del job (`JOBOBJECT_EXTENDED_LIMIT_INFORMATION`)."""

        _fields_: ClassVar[list[tuple[str, object]]] = [
            ("BasicLimitInformation", basic),
            ("IoInfo", io_counters),
            ("ProcessMemoryLimit", ctypes_module.c_size_t),
            ("JobMemoryLimit", ctypes_module.c_size_t),
            ("PeakProcessMemoryUsed", ctypes_module.c_size_t),
            ("PeakJobMemoryUsed", ctypes_module.c_size_t),
        ]

    return _JOBOBJECT_EXTENDED_LIMIT_INFORMATION


def _jobobject_structs() -> dict[str, type]:
    """Define y cachea las structs ctypes del Job Object (Windows-only).

    Returns:
        Dict con `EXTENDED_LIMIT` (`JOBOBJECT_EXTENDED_LIMIT_INFORMATION`),
        `BASIC_LIMIT` y `IO_COUNTERS` mapeados 1:1 al layout C de Windows.
    """
    global _JOB_STRUCTS
    if _JOB_STRUCTS is not None:
        return _JOB_STRUCTS
    import ctypes
    from ctypes import wintypes

    io_counters = _define_io_counters(ctypes)
    basic = _define_basic_limit(ctypes, wintypes)
    extended = _define_extended_limit(ctypes, basic, io_counters)
    _JOB_STRUCTS = {
        "IO_COUNTERS": io_counters,
        "BASIC_LIMIT": basic,
        "EXTENDED_LIMIT": extended,
    }
    return _JOB_STRUCTS


def _configure_kernel32(kernel32: Any) -> None:
    """Declara prototypes de kernel32 (evita truncar handles de 64 bits).

    Args:
        kernel32: DLL kernel32 (o fake compatible con atributos `argtypes`/
            `restype`).
    """
    import ctypes
    from ctypes import wintypes

    kernel32.CreateJobObjectW.restype = wintypes.HANDLE
    kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    kernel32.SetInformationJobObject.restype = wintypes.BOOL
    kernel32.SetInformationJobObject.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


class WindowsJobObjectMixin:
    """Metodos del backend `windows-jobobject` sobre kernel32."""

    @staticmethod
    def _apply_job_limits(
        kernel32: Any,
        ctypes_module: Any,
        structs: dict[str, type],
        job: Any,
    ) -> None:
        """Fija los limites extendidos del Job Object (best-effort, no aborta).

        Args:
            kernel32: DLL kernel32 (o fake compatible).
            ctypes_module: Modulo `ctypes` (inyectado para monkeypatch/test).
            structs: Structs del Job Object (`EXTENDED_LIMIT`).
            job: Handle del Job Object.
        """
        extended = structs["EXTENDED_LIMIT"]()
        extended.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_FLAGS
        extended.BasicLimitInformation.ActiveProcessLimit = JOB_OBJECT_ACTIVE_PROCESS
        extended.JobMemoryLimit = JOB_OBJECT_MEMORY_BYTES
        ok = kernel32.SetInformationJobObject(
            job,
            JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
            ctypes_module.byref(extended),
            ctypes_module.sizeof(extended),
        )
        if not ok:
            logger.warning(
                "sandbox_executor: SetInformationJobObject fallo (errno=%s)",
                ctypes_module.get_last_error() if os.name == "nt" else "n/a",
            )

    @staticmethod
    def _spawn_job_child(
        cmd: list[str], env: dict[str, str] | None, workdir: Path | None
    ) -> subprocess.Popen[str]:
        """Lanza el hijo sin ventana de consola, env limpio y cwd acotado.

        Args:
            cmd: Comando y argumentos.
            env: Variables extra inyectadas (allowlist + estas).
            workdir: Directorio de trabajo (opcional).

        Returns:
            Proceso hijo (`subprocess.Popen`) pendiente de asignar al job.
        """
        return subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=_build_safe_env(env),
            cwd=str(workdir) if workdir is not None else None,
            creationflags=CREATE_NO_WINDOW,
        )

    @staticmethod
    def _collect_job_result(
        proc: subprocess.Popen[str], timeout_s: float
    ) -> SandboxResult:
        """Espera al hijo del job y normaliza el resultado (timeout -> 124).

        Args:
            proc: Proceso hijo ya asignado al job.
            timeout_s: Timeout en segundos.

        Returns:
            SandboxResult con backend `windows-jobobject`.
        """
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            logger.warning(
                "sandbox_executor: timeout jobobject tras %.0fs", timeout_s
            )
            proc.kill()
            proc.communicate()
            return _timeout_result(timeout_s, BACKEND_JOB_OBJECT)
        return SandboxResult(
            stdout=stdout or "",
            stderr=stderr or "",
            returncode=proc.returncode,
            backend=BACKEND_JOB_OBJECT,
        )


def _run_in_job(
    executor: Any,
    kernel32: Any,
    ctypes_module: Any,
    structs: dict[str, type],
    job: Any,
    cmd: list[str],
    timeout_s: float,
    env: dict[str, str] | None,
    workdir: Path | None,
) -> SandboxResult:
    """Aplica limites, lanza y asigna el hijo al job, o degrada a subprocess."""
    executor._apply_job_limits(kernel32, ctypes_module, structs, job)
    proc = executor._spawn_job_child(cmd, env, workdir)
    if not kernel32.AssignProcessToJobObject(job, proc._handle):
        logger.warning(
            "sandbox_executor: AssignProcessToJobObject fallo; degrada a subprocess"
        )
        proc.kill()
        proc.communicate()
        return cast(
            SandboxResult,
            executor._run_subprocess(cmd, timeout_s, env, workdir),
        )
    return cast(SandboxResult, executor._collect_job_result(proc, timeout_s))


def run_jobobject(
    executor: Any,
    kernel32: Any,
    cmd: list[str],
    timeout_s: float,
    env: dict[str, str] | None,
    workdir: Path | None,
) -> SandboxResult:
    """Ejecuta el hijo en un Job Object con kernel32 y degrada a subprocess."""
    import ctypes

    _configure_kernel32(kernel32)
    structs = _jobobject_structs()
    job = kernel32.CreateJobObjectW(None, None)
    if not job:
        logger.warning(
            "sandbox_executor: CreateJobObjectW fallo (errno=%s); degrada a subprocess",
            ctypes.get_last_error() if os.name == "nt" else "n/a",
        )
        return cast(
            SandboxResult,
            executor._run_subprocess(cmd, timeout_s, env, workdir),
        )
    try:
        return _run_in_job(
            executor, kernel32, ctypes, structs, job,
            cmd, timeout_s, env, workdir,
        )
    finally:
        kernel32.CloseHandle(job)
