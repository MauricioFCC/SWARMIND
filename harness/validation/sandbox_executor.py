"""sandbox_executor.py — Sandbox efimero portable: Docker > Job Object > bwrap > subprocess.

WHAT: Fachada publica (re-exporta constantes/helpers y define `SandboxExecutor`
con backend automatico `docker`, `windows-jobobject`, `bwrap` o `subprocess`).
WHY: Credenciales/entorno se inyectan en runtime (no al contexto) y aislan
codigo generado por LLM (CWE-94) en PBT/mutation y tool calls.
WHERE: Implementacion en `sandbox_config.py`, `sandbox_process.py`, `sandbox_windows_job.py` y `sandbox_docker.py`.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import sys
import sysconfig
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from harness.validation import sandbox_docker as _docker
from harness.validation import sandbox_windows_job as _windows
from harness.validation.sandbox_config import (
    _IMAGE_TAG,
    BACKEND_BWRAP,
    BACKEND_DOCKER,
    BACKEND_JOB_OBJECT,
    BACKEND_SUBPROCESS,
    CREATE_NO_WINDOW,
    DEFAULT_IMAGE,
    DEFAULT_TIMEOUT_S,
    DOCKER_HARDENING,
    JOB_OBJECT_ACTIVE_PROCESS,
    JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
    JOB_OBJECT_LIMIT_ACTIVE_PROCESS,
    JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION,
    JOB_OBJECT_LIMIT_FLAGS,
    JOB_OBJECT_LIMIT_JOB_MEMORY,
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    JOB_OBJECT_MEMORY_BYTES,
    PYTHON_IN_CONTAINER,
    SAFE_ENV_KEYS,
    SAFE_PYTHON_ENV,
    SANDBOX_MEMORY,
    SANDBOX_PIDS,
    SANDBOX_RLIMIT_AS_BYTES,
    SANDBOX_RLIMIT_FSIZE_BYTES,
    SANDBOX_SITE_PACKAGES,
    SANDBOX_TMPFS,
    SANDBOX_USER,
    SANDBOX_WORKDIR,
    SandboxResult,
)
from harness.validation.sandbox_docker import (
    DockerBackendMixin,
    _docker_daemon_available,
    _docker_infra_failure,
    _ensure_docker_image,
    _ensure_docker_readable,
    _host_site_packages,
    _image_python_version,
)
from harness.validation.sandbox_process import (
    NativeBackendMixin,
    _build_rlimit_preexec,
    _build_safe_env,
    _decode_partial,
)
from harness.validation.sandbox_windows_job import (
    WindowsJobObjectMixin,
    _configure_kernel32,
    _jobobject_structs,
    _load_kernel32,
    run_jobobject,
)

__all__ = [
    "BACKEND_BWRAP", "BACKEND_DOCKER", "BACKEND_JOB_OBJECT", "BACKEND_SUBPROCESS",
    "CREATE_NO_WINDOW", "DEFAULT_IMAGE", "DEFAULT_TIMEOUT_S", "DOCKER_HARDENING",
    "JOB_OBJECT_ACTIVE_PROCESS", "JOB_OBJECT_EXTENDED_LIMIT_INFORMATION",
    "JOB_OBJECT_LIMIT_ACTIVE_PROCESS", "JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION",
    "JOB_OBJECT_LIMIT_FLAGS", "JOB_OBJECT_LIMIT_JOB_MEMORY",
    "JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE", "JOB_OBJECT_MEMORY_BYTES",
    "PYTHON_IN_CONTAINER", "SAFE_ENV_KEYS", "SAFE_PYTHON_ENV", "SANDBOX_MEMORY",
    "SANDBOX_PIDS", "SANDBOX_RLIMIT_AS_BYTES", "SANDBOX_RLIMIT_FSIZE_BYTES",
    "SANDBOX_SITE_PACKAGES", "SANDBOX_TMPFS", "SANDBOX_USER", "SANDBOX_WORKDIR",
    "_IMAGE_TAG", "Callable", "DockerBackendMixin", "NativeBackendMixin",
    "SandboxExecutor", "SandboxResult", "WindowsJobObjectMixin",
    "_build_rlimit_preexec", "_build_safe_env", "_configure_kernel32",
    "_decode_partial", "_detect_backend", "_docker_daemon_available",
    "_docker_infra_failure", "_docker_supplies_project_deps",
    "_ensure_docker_image", "_ensure_docker_readable", "_host_site_packages",
    "_image_python_version", "_jobobject_structs", "_load_kernel32",
    "dataclass", "re", "run_jobobject", "subprocess", "sysconfig",
]

logger = logging.getLogger("harness.validation.sandbox_executor")

_STATE_OWNERS: dict[str, object] = {
    "_KERNEL32": _windows,
    "_KERNEL32_LOADED": _windows,
    "_JOB_STRUCTS": _windows,
    "_DOCKER_DAEMON": _docker,
    "_DOCKER_INFRA_MARKERS": _docker,
    "_DOCKER_IMAGE_READY": _docker,
}


def __getattr__(name: str) -> object:
    """Expone el estado mutable de los submodulos sin copias obsoletas.

    Args:
        name: Nombre de atributo solicitado sobre la fachada.

    Returns:
        Valor vivo del submodulo dueno.

    Raises:
        AttributeError: Si el atributo no existe en la fachada ni submodulos.
    """
    owner = _STATE_OWNERS.get(name)
    if owner is not None:
        return getattr(owner, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _detect_backend() -> str:
    """Detecta el backend disponible por prioridad (nunca lanza).

    Returns:
        `BACKEND_DOCKER` > `BACKEND_JOB_OBJECT` (Windows) > `BACKEND_BWRAP`
        (Linux) > `BACKEND_SUBPROCESS`.
    """
    if shutil.which(BACKEND_DOCKER) is not None and _docker_daemon_available():
        return BACKEND_DOCKER
    if os.name == "nt" and _load_kernel32() is not None:
        return BACKEND_JOB_OBJECT
    if shutil.which(BACKEND_BWRAP) is not None:
        return BACKEND_BWRAP
    return BACKEND_SUBPROCESS


def _docker_supplies_project_deps(image: str) -> bool:
    """Indica si el backend docker puede aportar las dependencias del proyecto.

    Args:
        image: Imagen docker que se usaria para el script.

    Returns:
        True si POSIX, hay site-packages y el tag coincide con el interprete
        del host; False en otro caso.
    """
    if os.name != "posix" or _host_site_packages() is None:
        return False
    image_version = _image_python_version(image)
    return image_version is not None and image_version == sys.version_info[:2]


class SandboxExecutor(
    WindowsJobObjectMixin, DockerBackendMixin, NativeBackendMixin
):
    """Ejecutor aislado con deteccion de backend (docker > Job Object > bwrap > subprocess).

    Args:
        image: Imagen docker para el backend docker (default python slim).
    """

    def __init__(self, image: str = DEFAULT_IMAGE) -> None:
        """Detecta el backend disponible al construir.

        Args:
            image: Imagen del contenedor efimero (solo backend docker).
        """
        self._image = image
        self._backend = _detect_backend()

    @property
    def backend(self) -> str:
        """Backend activo (`docker`, `windows-jobobject`, `bwrap` o `subprocess`)."""
        return self._backend

    def run(
        self,
        cmd: list[str],
        timeout_s: float = DEFAULT_TIMEOUT_S,
        env: dict[str, str] | None = None,
    ) -> SandboxResult:
        """Ejecuta el comando aislado con timeout (nunca lanza).

        Args:
            cmd: Comando y argumentos (lista no vacia); timeout_s: timeout (> 0);
                env: variables inyectadas SOLO en runtime (nunca al contexto).

        Returns:
            SandboxResult (returncode != 0 o timeout se reportan, no lanzan).

        Raises:
            ValueError: Si cmd vacio o timeout invalido (WHAT+WHY+WHERE).
        """
        self._validate_request(cmd, timeout_s)
        if self._backend == BACKEND_DOCKER and not _ensure_docker_image(self._image):
            return self._run_host(cmd, timeout_s, env or {}, None)
        result = self._execute(cmd, timeout_s, env or {}, workdir=None)
        fallback = self._docker_infra_result(cmd, timeout_s, env, result)
        return fallback if fallback is not None else result

    def _docker_infra_result(
        self,
        cmd: list[str],
        timeout_s: float,
        env: dict[str, str] | None,
        result: SandboxResult,
    ) -> SandboxResult | None:
        """Degrada a host si el resultado docker es fallo de infraestructura."""
        if (
            self._backend != BACKEND_DOCKER
            or result.returncode == 0
            or not _docker_infra_failure(result.stderr)
        ):
            return None
        logger.warning(
            "sandbox_executor: docker fallo por infraestructura; "
            "degradando a sandbox nativo (WHAT=fallback "
            "WHY=%s WHERE=SandboxExecutor.run)",
            result.stderr.strip()[:200],
        )
        return self._run_host(cmd, timeout_s, env or {}, None)

    def _docker_script_viable(
        self, target_image: str, require_project_deps: bool
    ) -> bool:
        """True si el script puede ejecutarse en docker sin romper deps."""
        return self._backend == BACKEND_DOCKER and not (
            require_project_deps and not _docker_supplies_project_deps(target_image)
        )

    def _run_script_docker(
        self,
        script: Path,
        parent: Path,
        timeout_s: float,
        env: dict[str, str],
        target_image: str,
    ) -> SandboxResult:
        """Ejecuta el script en docker o degrada al host si falla la infra."""
        if not _ensure_docker_image(target_image):
            return self._run_host([sys.executable, str(script)], timeout_s, env, parent)
        _ensure_docker_readable(parent, script)
        cmd = [PYTHON_IN_CONTAINER, f"{SANDBOX_WORKDIR}/{script.name}"]
        result = self._execute(cmd, timeout_s, env, parent, target_image)
        if result.returncode == 0 or not _docker_infra_failure(result.stderr):
            return result
        logger.warning(
            "sandbox_executor: docker no disponible para %s; "
            "degradando al interprete host con sandbox nativo "
            "(WHAT=fallback WHY=%s WHERE=SandboxExecutor.run_script)",
            script.name,
            result.stderr.strip()[:200],
        )
        return self._run_host([sys.executable, str(script)], timeout_s, env, parent)

    def _warn_docker_deps_fallback(self, target_image: str) -> None:
        """Registra la degradacion por deps del proyecto ausentes en docker."""
        logger.warning(
            "sandbox_executor: docker no puede aportar deps del proyecto "
            "en %s con imagen %s (ABI distinto o site-packages ausente); "
            "ejecuto en el interprete host con sandbox nativo. WHY: los "
            "oraculos reales (hypothesis) necesitan las deps del proyecto. "
            "WHERE: SandboxExecutor.run_script",
            os.name,
            target_image,
        )

    def run_script(
        self,
        script_path: str | Path,
        *,
        timeout_s: float = DEFAULT_TIMEOUT_S,
        env: dict[str, str] | None = None,
        image: str | None = None,
        require_project_deps: bool = False,
    ) -> SandboxResult:
        """Ejecuta un script Python (codigo no confiable) de forma aislada.

        Args:
            script_path: Ruta del script; tambien acepta timeout_s (> 0), env
                runtime, image docker y require_project_deps (degrada al host
                si docker no puede aportar deps del proyecto).

        Returns:
            SandboxResult (timeout -> returncode 124; nunca lanza de ejecucion).

        Raises:
            ValueError: Si `script_path` es vacio o `timeout_s` no es positivo.
        """
        script = Path(script_path)
        self._validate_request([str(script)], timeout_s)
        return self._run_script_dispatch(
            script, timeout_s, env, image, require_project_deps
        )

    def _run_script_dispatch(
        self,
        script: Path,
        timeout_s: float,
        env: dict[str, str] | None,
        image: str | None,
        require_project_deps: bool,
    ) -> SandboxResult:
        """Elige docker o interprete host segun backend y deps requeridas."""
        parent = script.parent
        target_image = image or self._image
        if self._docker_script_viable(target_image, require_project_deps):
            return self._run_script_docker(
                script, parent, timeout_s, env or {}, target_image
            )
        if require_project_deps and self._backend == BACKEND_DOCKER:
            self._warn_docker_deps_fallback(target_image)
            return self._run_host(
                [sys.executable, str(script)], timeout_s, env or {}, parent
            )
        return self._execute(
            [sys.executable, str(script)], timeout_s, env or {}, parent
        )

    @staticmethod
    def _validate_request(cmd: list[str], timeout_s: float) -> None:
        """Valida el comando y el timeout (WHAT+WHY+WHERE).

        Args:
            cmd: Comando a ejecutar.
            timeout_s: Timeout en segundos.

        Raises:
            ValueError: Si cmd vacio o timeout no positivo.
        """
        if not cmd:
            raise ValueError(
                "WHAT: comando vacio. "
                "WHY: no hay nada que aislar. "
                "WHERE: SandboxExecutor.run/run_script"
            )
        if timeout_s <= 0:
            raise ValueError(
                f"WHAT: timeout invalido: {timeout_s}. "
                "WHY: debe ser positivo para acotar la ejecucion. "
                "WHERE: SandboxExecutor.run/run_script"
            )

    def _execute(
        self,
        cmd: list[str],
        timeout_s: float,
        env: dict[str, str],
        workdir: Path | None,
        image: str | None = None,
    ) -> SandboxResult:
        """Despacha al backend activo con los parametros de aislamiento.

        Args:
            cmd: Comando y argumentos.
            timeout_s: Timeout en segundos.
            env: Variables inyectadas en runtime.
            workdir: Directorio de trabajo (montado read-only en docker).
            image: Imagen docker (solo backend docker).

        Returns:
            SandboxResult del backend ejecutado.
        """
        if self._backend == BACKEND_DOCKER:
            return self._run_docker(cmd, timeout_s, env, workdir, image or self._image)
        if self._backend == BACKEND_JOB_OBJECT:
            return self._run_windows_jobobject(cmd, timeout_s, env, workdir)
        if self._backend == BACKEND_BWRAP:
            return self._run_bwrap(cmd, timeout_s, env, workdir)
        return self._run_subprocess(cmd, timeout_s, env, workdir)

    def _run_host(
        self,
        cmd: list[str],
        timeout_s: float,
        env: dict[str, str],
        workdir: Path | None,
    ) -> SandboxResult:
        """Ejecuta en el interprete host con el sandbox nativo del SO.

        Args:
            cmd: Comando con el interprete host (``sys.executable``).
            timeout_s: Timeout en segundos.
            env: Variables inyectadas en runtime.
            workdir: Directorio de trabajo del hijo (opcional).

        Returns:
            SandboxResult del sandbox nativo.
        """
        if os.name == "nt" and _load_kernel32() is not None:
            return self._run_windows_jobobject(cmd, timeout_s, env, workdir)
        return self._run_subprocess(cmd, timeout_s, env, workdir)

    def _run_windows_jobobject(
        self,
        cmd: list[str],
        timeout_s: float,
        env: dict[str, str] | None,
        workdir: Path | None = None,
    ) -> SandboxResult:
        """Ejecuta el hijo dentro de un Windows Job Object (portable, sin Docker).

        Args:
            cmd: Comando y argumentos.
            timeout_s: Timeout en segundos (> 0).
            env: Variables inyectadas en runtime (nunca al contexto).
            workdir: Directorio de trabajo del hijo (opcional).

        Returns:
            SandboxResult (timeout -> returncode 124, sin lanzar).
        """
        kernel32 = _load_kernel32()
        if kernel32 is None:
            logger.warning(
                "sandbox_executor: Kernel32 sin Job Object; degrada a subprocess"
            )
            return self._run_subprocess(cmd, timeout_s, env, workdir)
        return run_jobobject(self, kernel32, cmd, timeout_s, env, workdir)

    @staticmethod
    def _site_packages_mount(runtime_env: dict[str, str]) -> list[str]:
        """Monta el site-packages del host y lo expone via PYTHONPATH.

        Args:
            runtime_env: Entorno del contenedor (se inyecta `PYTHONPATH`).

        Returns:
            Fragmento de `docker run` con el bind-mount read-only del
            site-packages (lista vacia si no aplica).
        """
        if os.name != "posix":
            return []
        site_packages = _host_site_packages()
        if site_packages is None:
            return []
        existing = runtime_env.get("PYTHONPATH", "")
        runtime_env["PYTHONPATH"] = (
            f"{SANDBOX_SITE_PACKAGES}:{existing}"
            if existing
            else SANDBOX_SITE_PACKAGES
        )
        return ["-v", f"{site_packages}:{SANDBOX_SITE_PACKAGES}:ro"]
