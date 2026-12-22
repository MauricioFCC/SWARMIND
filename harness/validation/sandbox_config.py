"""sandbox_config.py — Constantes y resultado del sandbox efimero portable.

WHAT: Constantes de backends, Job Object de Windows, endurecimiento docker,
allowlist de entorno y rlimits POSIX, mas `SandboxResult`.
WHY: Separar configuracion pura de la implementacion de cada backend mantiene
cada modulo pequeno y sin dependencias circulares.
WHERE: Importado por `sandbox_executor` y los submodulos de backend.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: Timeout default de ejecucion (segundos).
DEFAULT_TIMEOUT_S = 120.0

# ---------------------------------------------------------------------------
# Backends disponibles y prioridad (deteccion en `_detect_backend`)
# ---------------------------------------------------------------------------

#: Backend docker (contenedor efimero endurecido).
BACKEND_DOCKER = "docker"
#: Backend Windows Job Object (nativo, portable, sin Docker).
BACKEND_JOB_OBJECT = "windows-jobobject"
#: Backend bubblewrap (namespaces en Linux).
BACKEND_BWRAP = "bwrap"
#: Backend subprocess (fallback universal, deteccion debil).
BACKEND_SUBPROCESS = "subprocess"

# ---------------------------------------------------------------------------
# Windows Job Object (portable, sin deps: ctypes sobre kernel32)
# ---------------------------------------------------------------------------

#: Clase de informacion `JobObjectExtendedLimitInformation` de SetInformationJobObject.
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
#: Maximo de procesos activos simultaneos en el job (anti fork-bomb).
JOB_OBJECT_ACTIVE_PROCESS = 128
#: Limite de memoria total del job (bytes).
JOB_OBJECT_MEMORY_BYTES = 2 * 1024**3
#: Flag de creacion de proceso: sin ventana de consola.
CREATE_NO_WINDOW = 0x08000000
#: `JOB_OBJECT_LIMIT_*`: mata el arbol al cerrar el ultimo handle del job.
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
#: `JOB_OBJECT_LIMIT_*`: aplica `ActiveProcessLimit`.
JOB_OBJECT_LIMIT_ACTIVE_PROCESS = 0x8
#: `JOB_OBJECT_LIMIT_*`: aplica `JobMemoryLimit`.
JOB_OBJECT_LIMIT_JOB_MEMORY = 0x200
#: `JOB_OBJECT_LIMIT_*`: mata el proceso ante excepcion no manejada.
JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION = 0x400

#: Flags de limite combinados aplicados SIEMPRE al Job Object.
JOB_OBJECT_LIMIT_FLAGS = (
    JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    | JOB_OBJECT_LIMIT_ACTIVE_PROCESS
    | JOB_OBJECT_LIMIT_JOB_MEMORY
    | JOB_OBJECT_LIMIT_DIE_ON_UNHANDLED_EXCEPTION
)

# ---------------------------------------------------------------------------
# Endurecimiento docker (CWE-94: aislamiento de codigo no confiable)
# ---------------------------------------------------------------------------

#: Limite de memoria del contenedor.
SANDBOX_MEMORY = "256m"
#: Limite de procesos del contenedor (anti fork-bomb).
SANDBOX_PIDS = "128"
#: Tmpfs efimero: read-write, sin exec, sin suid, con tamano acotado.
#: `/tmp` es la ruta DENTRO del contenedor (tmpfs efimero), no un temp del host.
SANDBOX_TMPFS = "/tmp:rw,noexec,nosuid,size=64m"  # nosec B108
#: Usuario sin privilegios (nobody:nogroup).
SANDBOX_USER = "65534:65534"
#: Punto de montaje read-only del workdir dentro del contenedor.
SANDBOX_WORKDIR = "/work"
#: Punto de montaje read-only del site-packages del host dentro del contenedor.
#: WHY: la imagen base (python:3.12-slim) no trae las deps del proyecto
#: (hypothesis, etc.); el codigo generado por el agente las necesita.
SANDBOX_SITE_PACKAGES = "/opt/sandbox-site"
#: Interprete Python disponible en la imagen docker por defecto.
PYTHON_IN_CONTAINER = "python"
#: Imagen docker por defecto (slim, sin dependencias del proyecto).
DEFAULT_IMAGE = "python:3.12-slim"
#: Tag `python:<major>.<minor>[-sufijo]` del que se puede inferir el ABI.
_IMAGE_TAG = re.compile(r"^python:(\d+)\.(\d+)(?:[-@][\w.\-:]+)?$")

#: Flags de endurecimiento aplicados SIEMPRE al `docker run`.
DOCKER_HARDENING: tuple[str, ...] = (
    "--network", "none",
    "--read-only",
    "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges",
    "--pids-limit", SANDBOX_PIDS,
    "--memory", SANDBOX_MEMORY,
    "--tmpfs", SANDBOX_TMPFS,
    "--user", SANDBOX_USER,
)

# ---------------------------------------------------------------------------
# Allowlist de entorno para el backend subprocess
# ---------------------------------------------------------------------------

#: Claves de entorno permitidas (minimo funcional del interprete/venv).
SAFE_ENV_KEYS: tuple[str, ...] = (
    "PATH",
    "SYSTEMROOT",
    "TEMP",
    "TMP",
    "PATHEXT",
    "COMSPEC",
    "NUMBER_OF_PROCESSORS",
    "LANG",
    "VIRTUAL_ENV",
    "APPDATA",
    "LOCALAPPDATA",
)

#: Variables Python forzadas en el subproceso aislado.
SAFE_PYTHON_ENV: dict[str, str] = {
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONNOUSERSITE": "1",
    "PYTHONIOENCODING": "utf-8",
}

# ---------------------------------------------------------------------------
# Limites de recursos (rlimits POSIX, best-effort)
# ---------------------------------------------------------------------------

#: Limite de memoria virtual del subproceso (bytes).
SANDBOX_RLIMIT_AS_BYTES: int = 2 * 1024 * 1024 * 1024
#: Limite de tamano de archivo escrito por el subproceso (bytes).
SANDBOX_RLIMIT_FSIZE_BYTES: int = 64 * 1024 * 1024


@dataclass(frozen=True)
class SandboxResult:
    """Resultado de una ejecucion aislada.

    Attributes:
        stdout: Salida estandar (recortada por el caller si hace falta).
        stderr: Salida de error.
        returncode: Codigo de salida del proceso (124 = timeout).
        backend: Backend usado ("docker", "windows-jobobject", "bwrap" o
            "subprocess").
    """

    stdout: str
    stderr: str
    returncode: int
    backend: str


def _timeout_result(timeout_s: float, backend: str, stdout: str = "") -> SandboxResult:
    """Construye el resultado canonico de timeout (returncode 124).

    Args:
        timeout_s: Timeout aplicado en segundos.
        backend: Backend que reporta el timeout.
        stdout: Salida parcial capturada (opcional).

    Returns:
        SandboxResult con codigo 124 y stderr accionable.
    """
    return SandboxResult(
        stdout=stdout,
        stderr=f"timeout tras {timeout_s}s",
        returncode=124,
        backend=backend,
    )
