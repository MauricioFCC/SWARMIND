"""Ejecutor de mutantes sin ``fork`` (compatible con Windows nativo, SP-17).

WHAT: ejecuta los tests seleccionados contra un mutante en un subproceso
aislado. En lugar de mutmut (que exige ``os.fork`` y falla en Windows), escribe
el modulo mutado a un archivo temporal e inyecta un ``sitecustomize.py`` en
``PYTHONPATH`` que intercepta la importacion del modulo objetivo mediante un
``MetaPathFinder``. WHY: permite medicion real de mutacion multiplataforma sin
modificar el arbol de trabajo ni dejar archivos sucios. WHERE: lo consume
``harness.quality.mutation_campaign``.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from harness.quality.mutation_generator import GeneratedMutant

logger = logging.getLogger("harness.quality.mutation_runner")

#: Timeout por mutante (segundos); un timeout se cuenta como mutante muerto.
DEFAULT_TIMEOUT_S = 30.0

#: Plantilla del ``sitecustomize`` inyectado en cada subproceso mutante.
_SITECUSTOMIZE = '''"""Carga el mutante SP-17 indicado por entorno (archivo temporal)."""
import importlib.abc
import importlib.util
import os
import sys

_MODULE = os.environ.get("SWARMIND_MUTANT_MODULE", "")
_PATH = os.environ.get("SWARMIND_MUTANT_FILE", "")
if _MODULE and _PATH:
    class _MutantFinder(importlib.abc.MetaPathFinder):
        """Intercepta solo el modulo objetivo y carga la fuente mutada."""

        def find_spec(self, fullname, path=None, target=None):
            """Devuelve el spec del mutante para ``fullname``."""
            if fullname != _MODULE:
                return None
            return importlib.util.spec_from_file_location(fullname, _PATH)

    sys.meta_path.insert(0, _MutantFinder())
'''


def module_name_for(rel_file: str) -> str:
    """Convierte una ruta relativa ``.py`` en nombre de modulo importable.

    Args:
        rel_file: Ruta relativa POSIX (p. ej. ``harness/kernel/mailbox.py``).

    Returns:
        Nombre dotted (``harness.kernel.mailbox``).
    """
    normalized = rel_file.replace("\\", "/")
    stem = normalized.removesuffix(".py").strip("/")
    parts = [part for part in stem.split("/") if part]
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def run_baseline(
    tests: Sequence[str],
    *,
    root: Path,
    python_exe: str | None = None,
    timeout: float = DEFAULT_TIMEOUT_S,
) -> None:
    """Verifica que los tests pasan sobre el codigo original (baseline)."""
    env = _base_env(root)
    command = _pytest_command(tests, python_exe)
    completed = _run_pytest(command, root, env, timeout)
    if completed is None:
        raise RuntimeError(
            "mutation_runner | WHAT=baseline_timeout | "
            f"WHY={timeout}s | WHERE=run_baseline | tests={list(tests)}"
        )
    if completed.returncode != 0:
        output = (completed.stdout + "\n" + completed.stderr).strip()[-800:]
        raise RuntimeError(
            "mutation_runner | WHAT=baseline_rojo | "
            f"WHY=exit_{completed.returncode} | WHERE=run_baseline | "
            f"tests={list(tests)} | salida={output}"
        )


def run_mutant(
    mutant: GeneratedMutant,
    tests: Sequence[str],
    *,
    root: Path,
    python_exe: str | None = None,
    timeout: float = DEFAULT_TIMEOUT_S,
) -> str:
    """Ejecuta los tests contra un mutante (``killed`` | ``survived``).

    Args:
        mutant: Mutante con su fuente completa.
        tests: Tests relativos a ``root``.
        root: Raiz del repo.
        python_exe: Interprete (default ``sys.executable``).
        timeout: Timeout del subproceso en segundos.

    Returns:
        ``"killed"`` si los tests fallan o expiran; ``"survived"`` si pasan.
    """
    with tempfile.TemporaryDirectory(prefix="swarmind_mutant_") as raw_dir:
        env = _mutant_env(mutant, Path(raw_dir), root)
        command = _pytest_command(tests, python_exe)
        completed = _run_pytest(command, root, env, timeout)
    if completed is None:
        return "killed"
    return "survived" if completed.returncode == 0 else "killed"


def _mutant_env(
    mutant: GeneratedMutant, plugin_dir: Path, root: Path
) -> dict[str, str]:
    """Escribe el mutante y el ``sitecustomize`` y prepara el entorno.

    Args:
        mutant: Mutante a inyectar.
        plugin_dir: Directorio temporal del plugin.
        root: Raiz del repo.

    Returns:
        Entorno del subproceso con el modulo mutante configurado.
    """
    mutant_path = plugin_dir / "mutant_module.py"
    mutant_path.write_text(mutant.source, encoding="utf-8")
    (plugin_dir / "sitecustomize.py").write_text(_SITECUSTOMIZE, encoding="utf-8")
    env = _base_env(root)
    env["PYTHONPATH"] = _join_pythonpath(plugin_dir, root, env.get("PYTHONPATH", ""))
    env["SWARMIND_MUTANT_MODULE"] = module_name_for(mutant.file)
    env["SWARMIND_MUTANT_FILE"] = str(mutant_path)
    return env


def _run_pytest(
    command: list[str], root: Path, env: dict[str, str], timeout: float
) -> subprocess.CompletedProcess[str] | None:
    """Ejecuta pytest en subproceso; devuelve ``None`` ante timeout."""
    try:
        return subprocess.run(
            command,
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        logger.warning(
            "WHAT: pytest expiro | WHY: %s | WHERE: _run_pytest | command=%s",
            exc,
            command[:3],
        )
        return None


def _pytest_command(
    tests: Sequence[str], python_exe: str | None
) -> list[str]:
    """Construye el comando pytest acotado y determinista del runner.

    Args:
        tests: Tests seleccionados.
        python_exe: Interprete o ``None``.

    Returns:
        Lista de argumentos para ``subprocess.run``.
    """
    executable = python_exe or sys.executable
    return [
        executable,
        "-m",
        "pytest",
        *tests,
        "-q",
        "-x",
        "--no-header",
        "--tb=no",
        "-p",
        "no:cacheprovider",
        "-o",
        "addopts=",
    ]


def _base_env(root: Path) -> dict[str, str]:
    """Crea un entorno de subproceso sin efectos laterales de bytecode.

    Args:
        root: Raiz del repo.

    Returns:
        Copia de ``os.environ`` con flags seguros y ``PYTHONPATH`` basico.
    """
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = _join_pythonpath(root, existing)
    env.pop("SWARMIND_MUTANT_MODULE", None)
    env.pop("SWARMIND_MUTANT_FILE", None)
    return env


def _join_pythonpath(*entries: Path | str) -> str:
    """Une entradas de ``PYTHONPATH`` omitiendo vacios y duplicados.

    Args:
        *entries: Rutas o cadenas a unir.

    Returns:
        Cadena para ``PYTHONPATH`` con ``os.pathsep``.
    """
    result: list[str] = []
    for entry in entries:
        if isinstance(entry, Path):
            text = str(entry)
        else:
            text = entry or ""
        for part in text.split(os.pathsep):
            if part and part not in result:
                result.append(part)
    return os.pathsep.join(result)


__all__ = [
    "DEFAULT_TIMEOUT_S",
    "module_name_for",
    "run_baseline",
    "run_mutant",
]
