"""sandbox_docker.py — Backend docker efimero endurecido y sus helpers.

WHAT: Deteccion de daemon/imagen, montaje read-only del site-packages,
permisos legibles del workdir y ejecucion `docker run` con `DOCKER_HARDENING`.
WHY: El aislamiento fuerte por contenedor concentra aqui su infraestructura
sin mezclar constantes ni backends nativos.
WHERE: Usado por la fachada `sandbox_executor` y `SandboxExecutor`.
"""

from __future__ import annotations

import logging
import subprocess
import sysconfig
from collections.abc import Callable
from pathlib import Path

from harness.validation.sandbox_config import (
    _IMAGE_TAG,
    DOCKER_HARDENING,
    SANDBOX_WORKDIR,
    SandboxResult,
    _timeout_result,
)

logger = logging.getLogger("harness.validation.sandbox_executor")


def _host_site_packages() -> Path | None:
    """Devuelve el site-packages del interprete actual (venv) si existe.

    Returns:
        Ruta al site-packages del host, o None si no es un directorio valido
        (nunca lanza: el mount es best-effort).
    """
    try:
        purelib = sysconfig.get_paths().get("purelib")
    except (KeyError, OSError) as exc:
        logger.warning(
            "sandbox_executor: site-packages no resuelto "
            "(WHAT=sysconfig sin purelib WHY=%s WHERE=_host_site_packages)",
            exc,
        )
        return None
    if not purelib:
        return None
    path = Path(purelib)
    return path if path.is_dir() else None


def _image_python_version(image: str) -> tuple[int, int] | None:
    """Infiere el interprete `major.minor` de una imagen docker tipo ``python``.

    Args:
        image: Referencia de imagen (``python:3.14-slim``, ``python@sha256:...``).

    Returns:
        Version ``(major, minor)`` del interprete de la imagen, o ``None`` si el
        tag no la declara (imagen custom, digest, ``python:slim``).
    """
    if not isinstance(image, str):
        return None
    match = _IMAGE_TAG.fullmatch(image.strip())
    if match is None:
        return None
    return int(match.group(1)), int(match.group(2))


def _ensure_docker_readable(workdir: Path, script: Path) -> None:
    """Relaja permisos del mount docker para el usuario sin privilegios.

    Args:
        workdir: Directorio montado en `/work` (se hace 0o755).
        script: Script dentro del workdir (se hace 0o644).
    """
    for path, mode in ((workdir, 0o755), (script, 0o644)):
        try:
            path.chmod(mode)
        except OSError as e:
            logger.warning(
                "sandbox_executor: chmod fallo en %s (WHAT=permiso permisivo "
                "WHY=%s WHERE=_ensure_docker_readable)", path, e,
            )


#: Cache del probe del daemon docker (None = aun no medido).
_DOCKER_DAEMON: bool | None = None

#: Marcadores de fallo de INFRAESTRUCTURA docker (no del codigo ejecutado).
#: Cuando aparecen, se degrada al sandbox nativo en vez de reportar rc != 0.
_DOCKER_INFRA_MARKERS: tuple[str, ...] = (
    "failed to connect to the docker api",
    "cannot connect to the docker daemon",
    "error during connect",
    "is the docker daemon running",
    "docker: not found",
    "unable to find image",
    "pull access denied",
    "manifest unknown",
    "no such image",
    "error response from daemon",
)


def _docker_daemon_available() -> bool:
    """True si el daemon docker responde (no basta con el CLI en PATH).

    Returns:
        True si `docker info` responde con version; False en otro caso
        (CLI ausente, daemon apagado, timeout) — nunca lanza.
    """
    global _DOCKER_DAEMON
    if _DOCKER_DAEMON is not None:
        return _DOCKER_DAEMON
    try:
        proc = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        _DOCKER_DAEMON = proc.returncode == 0 and bool(proc.stdout.strip())
    except (OSError, subprocess.SubprocessError):
        _DOCKER_DAEMON = False
    if not _DOCKER_DAEMON:
        logger.warning(
            "sandbox_executor: CLI docker presente pero daemon no responde; "
            "se usa el sandbox nativo (Job Object/bwrap/subprocess)"
        )
    return _DOCKER_DAEMON


def _docker_infra_failure(stderr: str) -> bool:
    """True si el stderr de `docker run` indica un fallo de infraestructura.

    Args:
        stderr: Salida de error del comando docker.

    Returns:
        True si coincide con un marcador conocido (daemon caido, imagen no
        disponible); False si el fallo proviene del codigo ejecutado.
    """
    texto = (stderr or "").lower()
    return any(marcador in texto for marcador in _DOCKER_INFRA_MARKERS)


#: Imagenes docker ya verificadas/descargadas en este proceso.
_DOCKER_IMAGE_READY: set[str] = set()


def _image_present(image: str) -> bool:
    """True si la imagen ya existe localmente (`docker image inspect`)."""
    inspeccion = subprocess.run(
        ["docker", "image", "inspect", image],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    return inspeccion.returncode == 0


def _pull_image(image: str) -> bool:
    """Descarga la imagen una vez; False si `docker pull` falla."""
    logger.info(
        "sandbox_executor: imagen %s ausente; docker pull (una vez)", image
    )
    pull = subprocess.run(
        ["docker", "pull", image],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    if pull.returncode != 0:
        logger.warning(
            "sandbox_executor: docker pull %s fallo: %s",
            image,
            (pull.stderr or "").strip()[:200],
        )
        return False
    return True


def _warm_image(image: str) -> None:
    """Calienta el arranque del contenedor para no agotar el timeout real."""
    subprocess.run(
        ["docker", "run", "--rm", "--network", "none", image,
         "python", "-c", "pass"],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def _ensure_docker_image(image: str) -> bool:
    """Garantiza que la imagen exista ANTES de ejecutar codigo con timeout.

    Args:
        image: Referencia de la imagen docker.

    Returns:
        True si la imagen esta disponible; False si el pull fallo o no hay
        daemon (el caller debe degradar al sandbox nativo).
    """
    if image in _DOCKER_IMAGE_READY:
        return True
    try:
        if not _image_present(image) and not _pull_image(image):
            return False
        _warm_image(image)
    except (OSError, subprocess.SubprocessError) as exc:
        logger.warning("sandbox_executor: no se pudo preparar %s: %s", image, exc)
        return False
    _DOCKER_IMAGE_READY.add(image)
    return True


def _run_docker_process(
    docker_cmd: list[str], timeout_s: float
) -> SandboxResult:
    """Ejecuta `docker run` con timeout y normaliza resultado o 124.

    Args:
        docker_cmd: Argumentos completos de docker run.
        timeout_s: Timeout en segundos.

    Returns:
        SandboxResult con backend `docker`.
    """
    try:
        proc = subprocess.run(
            docker_cmd, capture_output=True, text=True,
            timeout=timeout_s, check=False,
        )
    except subprocess.TimeoutExpired:
        logger.warning("sandbox_executor: timeout docker tras %.0fs", timeout_s)
        return _timeout_result(timeout_s, "docker")
    return SandboxResult(
        stdout=proc.stdout or "",
        stderr=proc.stderr or "",
        returncode=proc.returncode,
        backend="docker",
    )


class DockerBackendMixin:
    """Metodo del backend docker sobre `SandboxExecutor`."""

    _image: str
    _site_packages_mount: Callable[[dict[str, str]], list[str]]

    def _docker_command(
        self,
        cmd: list[str],
        workdir: Path | None,
        runtime_env: dict[str, str],
        image: str | None,
    ) -> list[str]:
        """Construye `docker run` endurecido con mounts y variables -e."""
        docker_cmd = ["docker", "run", "--rm", *DOCKER_HARDENING]
        if workdir is not None:
            docker_cmd += [
                "-v", f"{workdir}:{SANDBOX_WORKDIR}:ro",
                "--workdir", SANDBOX_WORKDIR,
            ]
            docker_cmd += self._site_packages_mount(runtime_env)
        for key, value in runtime_env.items():
            docker_cmd += ["-e", f"{key}={value}"]
        return [*docker_cmd, image or self._image, *cmd]

    def _run_docker(
        self,
        cmd: list[str],
        timeout_s: float,
        env: dict[str, str],
        workdir: Path | None = None,
        image: str | None = None,
    ) -> SandboxResult:
        """Ejecuta en contenedor efimero (--rm) endurecido con env inyectado.

        Args:
            cmd: Comando dentro del contenedor.
            timeout_s: Timeout.
            env: Variables inyectadas con -e (nunca en el contexto).
            workdir: Directorio a montar read-only en /work (opcional).
            image: Imagen docker (default: la del constructor).

        Returns:
            SandboxResult del contenedor (timeout -> returncode 124).
        """
        runtime_env = dict(env)
        docker_cmd = self._docker_command(cmd, workdir, runtime_env, image)
        return _run_docker_process(docker_cmd, timeout_s)
