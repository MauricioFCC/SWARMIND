# mypy: ignore-errors
"""sandbox_process.py — Entorno limpio, rlimits, bwrap y subprocess.

WHAT: Helpers de entorno (allowlist), rlimits POSIX best-effort y mixin con
los backends nativos `bwrap` y `subprocess`.
WHY: Agrupa la ejecucion sin contenedor manteniendo cada funcion corta y
aislando el comportamiento exacto que usaba `sandbox_executor`.
WHERE: Usado por `SandboxExecutor` en la fachada `sandbox_executor`.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from harness.validation.sandbox_config import (
    BACKEND_BWRAP,
    SAFE_ENV_KEYS,
    SAFE_PYTHON_ENV,
    SANDBOX_PIDS,
    SANDBOX_RLIMIT_AS_BYTES,
    SANDBOX_RLIMIT_FSIZE_BYTES,
    SandboxResult,
    _timeout_result,
)

logger = logging.getLogger("harness.validation.sandbox_executor")


def _build_safe_env(env: dict[str, str] | None) -> dict[str, str]:
    """Construye un entorno minimo (allowlist) sin secretos del proceso padre.

    Args:
        env: Variables inyectadas explicitamente en runtime (no van al contexto).

    Returns:
        Entorno con solo `SAFE_ENV_KEYS` presentes + flags Python + `env` inyectado.
    """
    safe: dict[str, str] = {
        key: os.environ[key] for key in SAFE_ENV_KEYS if key in os.environ
    }
    safe.update(SAFE_PYTHON_ENV)
    if env:
        safe.update(env)
    return safe


def _decode_partial(value: object) -> str:
    """Decodifica salida parcial de un timeout (puede ser bytes o str).

    Args:
        value: Salida cruda expuesta por `subprocess.TimeoutExpired`.

    Returns:
        Texto decodificado (vacio si no hay salida).
    """
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value or "")


def _rlimit_pairs(timeout_s: float, resource: object) -> list[tuple[int, int]]:
    """Recolecta pares (id, valor) de rlimits soportados por la plataforma.

    Args:
        timeout_s: Timeout de ejecucion; acota `RLIMIT_CPU`.
        resource: Modulo `resource` (inyectable en tests).

    Returns:
        Lista de pares `(resource_id, value)` disponibles.
    """
    cpu_seconds = max(1, int(timeout_s) + 2)
    limits: list[tuple[int, int]] = []
    for attr, value in (
        ("RLIMIT_CPU", cpu_seconds),
        ("RLIMIT_AS", SANDBOX_RLIMIT_AS_BYTES),
        ("RLIMIT_NPROC", int(SANDBOX_PIDS)),
        ("RLIMIT_FSIZE", SANDBOX_RLIMIT_FSIZE_BYTES),
    ):
        resource_id = getattr(resource, attr, None)
        if resource_id is not None:
            limits.append((resource_id, value))
    return limits


def _apply_limit(resource: object, resource_id: int, value: int) -> None:
    """Aplica un rlimit best-effort y registra el fallo sin abortar.

    Args:
        resource: Modulo `resource`.
        resource_id: Identificador de rlimit.
        value: Valor a fijar.
    """
    try:
        resource.setrlimit(resource_id, (value, value))
    except (ValueError, OSError) as exc:
        logger.warning(
            "sandbox_executor: rlimit no aplicado (WHAT=setrlimit "
            "WHY=%s WHERE=_apply_limit)", exc,
        )


def _apply_limits(limits: list[tuple[int, int]], resource: object) -> None:
    """Aplica la lista de rlimits (ignora los no soportados con log).

    Args:
        limits: Pares `(resource_id, value)`.
        resource: Modulo `resource`.
    """
    for resource_id, value in limits:
        _apply_limit(resource, resource_id, value)


def _build_rlimit_preexec(timeout_s: float) -> Callable[[], None]:
    """Construye un `preexec_fn` POSIX que aplica rlimits best-effort.

    Args:
        timeout_s: Timeout de ejecucion; acota `RLIMIT_CPU`.

    Returns:
        Callable para `preexec_fn` que ignora (no aborta) los rlimits no
        soportados por la plataforma.
    """
    import resource

    limits = _rlimit_pairs(timeout_s, resource)
    return lambda: _apply_limits(limits, resource)


def _bwrap_ro_binds() -> list[str]:
    """Arma los binds read-only del sistema e interprete para bwrap.

    Returns:
        Lista de argumentos `--ro-bind origen origen`.
    """
    binds: list[str] = []
    vistos: set[str] = set()
    for ruta in ("/usr", "/bin", "/lib", "/lib64", "/etc",
                 sys.prefix, sys.base_prefix):
        if ruta in vistos or not Path(ruta).exists():
            continue
        vistos.add(ruta)
        binds += ["--ro-bind", ruta, ruta]
    return binds


def _build_bwrap_cmd(cmd: list[str], parent: str) -> list[str]:
    """Construye el comando bwrap con namespaces y binds read-only.

    Args:
        cmd: Comando a ejecutar dentro del namespace.
        parent: Directorio padre del script (montado read-only y cwd).

    Returns:
        Argumentos completos para `subprocess.run`.
    """
    return [
        BACKEND_BWRAP,
        "--unshare-all",
        "--die-with-parent",
        "--new-session",
        *_bwrap_ro_binds(),
        "--ro-bind", parent, parent,
        "--proc", "/proc",
        "--dev", "/dev",
        "--tmpfs", "/tmp",  # nosec B108
        "--chdir", parent,
        "--",
        *cmd,
    ]


def _run_bwrap_process(
    bwrap_cmd: list[str], timeout_s: float, env: dict[str, str] | None
) -> SandboxResult:
    """Ejecuta bwrap y normaliza salida o timeout (backend `bwrap`)."""
    try:
        proc = subprocess.run(
            bwrap_cmd, capture_output=True, text=True, timeout=timeout_s,
            check=False, env=_build_safe_env(env),
        )
    except subprocess.TimeoutExpired:
        logger.warning("sandbox_executor: timeout bwrap tras %.0fs", timeout_s)
        return _timeout_result(timeout_s, BACKEND_BWRAP)
    return SandboxResult(
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
        returncode=proc.returncode,
        backend=BACKEND_BWRAP,
    )


def _subprocess_kwargs(
    timeout_s: float,
    env: dict[str, str] | None,
    workdir: Path | None,
) -> dict[str, object]:
    """Construye kwargs de `subprocess.run` con env limpio y rlimits."""
    kwargs: dict[str, object] = {
        "capture_output": True,
        "text": True,
        "timeout": timeout_s,
        "env": _build_safe_env(env),
    }
    if workdir is not None:
        kwargs["cwd"] = str(workdir)
    if os.name == "posix":
        kwargs["start_new_session"] = True
        kwargs["preexec_fn"] = _build_rlimit_preexec(timeout_s)
    else:
        logger.debug(
            "sandbox_executor: rlimits/start_new_session no disponibles en %s",
            os.name,
        )
    return kwargs


class NativeBackendMixin:
    """Backends nativos: bubblewrap (Linux) y subprocess (fallback)."""

    def _run_bwrap(
        self,
        cmd: list[str],
        timeout_s: float,
        env: dict[str, str] | None,
        workdir: Path | None = None,
    ) -> SandboxResult:
        """Ejecuta con bubblewrap (namespaces) en Linux; fallback si falta workdir.

        Args:
            cmd: Comando y argumentos.
            timeout_s: Timeout en segundos.
            env: Variables inyectadas en runtime.
            workdir: Directorio a montar read-only y usar como cwd; si es
                `None` no hay raiz que aislar y se degrada a `_run_subprocess`.

        Returns:
            SandboxResult con backend `bwrap` (timeout -> returncode 124).
        """
        if workdir is None:
            logger.warning(
                "sandbox_executor: backend bwrap requiere workdir; "
                "degrada a subprocess"
            )
            return self._run_subprocess(cmd, timeout_s, env, workdir)
        parent = str(workdir)
        return _run_bwrap_process(_build_bwrap_cmd(cmd, parent), timeout_s, env)

    def _run_subprocess(
        self,
        cmd: list[str],
        timeout_s: float,
        env: dict[str, str] | None,
        workdir: Path | None = None,
    ) -> SandboxResult:
        """Ejecuta en subproceso con env limpio, cwd y rlimits best-effort.

        Args:
            cmd: Comando; timeout_s: timeout; env: variables extra; workdir:
                directorio de trabajo opcional.

        Returns:
            SandboxResult (timeout -> returncode 124, sin lanzar).
        """
        kwargs = _subprocess_kwargs(timeout_s, env, workdir)
        try:
            proc = subprocess.run(cmd, check=False, **kwargs)  # type: ignore[arg-type]
        except subprocess.TimeoutExpired as exc:
            logger.warning("sandbox_executor: timeout tras %.0fs (%s)", timeout_s, cmd[0])
            return _timeout_result(
                timeout_s, "subprocess", _decode_partial(exc.stdout)
            )
        return SandboxResult(
            stdout=proc.stdout or "",
            stderr=proc.stderr or "",
            returncode=proc.returncode,
            backend="subprocess",
        )
