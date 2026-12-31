"""supply_chain.py — SBOM, manifiesto de artefactos y attestation (SP-12).

WHAT: genera un SBOM determinista (dependencias declaradas + ``uv.lock``),
hashea artefactos con sha256 en streaming, verifica el manifiesto y detecta
binarios nativos versionados (``.dll``/``.so``/``.exe``/``.pyd``...).

WHY: la cadena de suministro del harness debe ser reproducible y auditable
antes de firmar releases; un binario opaco en el repo rompe la revisión.

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``; CLI ``scripts/supply_chain.py``.

Complejidad: O(Σ bytes de artefactos) tiempo, O(1) memoria por archivo.
"""

from __future__ import annotations

import hashlib
import json
import os
import tomllib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import starmap
from pathlib import Path

#: Versión de los formatos SBOM/manifiesto.
SCHEMA_VERSION = 1

#: Extensiones de binarios nativos prohibidas en el árbol versionado.
BINARY_SUFFIXES: frozenset[str] = frozenset({".dll", ".so", ".dylib", ".exe", ".pyd", ".ocx", ".bin"})

#: Directorios ignorados en manifiestos y escaneos.
_SKIP_DIRS: frozenset[str] = frozenset(
    {".git", "__pycache__", ".venv", "venv", "node_modules", ".mypy_cache", ".ruff_cache", ".pytest_cache"}
)

#: Tamaño de bloque para hashing en streaming (SMP6: memoria acotada).
_CHUNK_SIZE: int = 65536


@dataclass(frozen=True)
class SbomComponent:
    """Componente bloqueado en ``uv.lock``.

    Args:
        name: Nombre del paquete.
        version: Versión fijada.
        source: Origen declarado (por defecto ``uv.lock``).
    """

    name: str
    version: str
    source: str = "uv.lock"

    def to_dict(self) -> dict[str, str]:
        """Serializa el componente.

        Returns:
            Dict con name/version/source.
        """
        return {"name": self.name, "version": self.version, "source": self.source}


def _project_metadata(root: Path) -> tuple[str, str, list[str]]:
    """Lee nombre, versión y dependencias declaradas de pyproject.

    Args:
        root: Raíz del repo.

    Returns:
        ``(name, version, dependencies)``.

    Raises:
        ValueError: Si falta pyproject o es inválido.
    """
    path = root / "pyproject.toml"
    if not path.is_file():
        raise ValueError(f"falta pyproject.toml en {root}")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"pyproject illegible: {exc}") from exc
    project = data.get("project", {})
    deps = [str(dep) for dep in project.get("dependencies", [])]
    for extra_deps in sorted(project.get("optional-dependencies", {}).values()):
        deps.extend(str(dep) for dep in extra_deps)
    return str(project.get("name", "")), str(project.get("version", "")), sorted(deps)


def _locked_components(root: Path) -> tuple[SbomComponent, ...]:
    """Extrae componentes de ``uv.lock`` si existe.

    Args:
        root: Raíz del repo.

    Returns:
        Tupla ordenada de ``SbomComponent``.
    """
    path = root / "uv.lock"
    if not path.is_file():
        return ()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ()
    locked: dict[str, str] = {}
    for item in data.get("package", []):
        if isinstance(item, dict) and isinstance(item.get("name"), str) and isinstance(item.get("version"), str):
            locked[item["name"]] = item["version"]
    return tuple(starmap(SbomComponent, sorted(locked.items())))


def build_sbom(root: Path) -> dict[str, object]:
    """Construye un SBOM determinista (sin timestamps).

    Args:
        root: Raíz del repo.

    Returns:
        Dict SBOM con proyecto, dependencias declaradas y componentes fijados.

    Raises:
        ValueError: Si pyproject falta o es inválido.
    """
    base = root.resolve()
    name, version, declared = _project_metadata(base)
    locked = _locked_components(base)
    return {
        "schema_version": SCHEMA_VERSION,
        "project": name,
        "version": version,
        "declared_dependencies": declared,
        "components": [component.to_dict() for component in locked],
    }


def verify_sbom(data: Mapping[str, object]) -> list[str]:
    """Valida la estructura de un SBOM.

    Args:
        data: Dict SBOM.

    Returns:
        Lista de incidencias (vacía si es válido).
    """
    errors: list[str] = []
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version invalido")
    if not isinstance(data.get("project"), str) or not data.get("project"):
        errors.append("project vacio")
    if not isinstance(data.get("version"), str):
        errors.append("version debe ser string")
    declared = data.get("declared_dependencies")
    if not isinstance(declared, list) or not all(isinstance(item, str) for item in declared):
        errors.append("declared_dependencies debe ser lista de strings")
    components = data.get("components")
    if not isinstance(components, list):
        errors.append("components debe ser lista")
        return errors
    errors.extend(
        "componente incompleto"
        for item in components
        if not isinstance(item, dict) or not all(k in item for k in ("name", "version", "source"))
    )
    return errors


def hash_file(path: Path) -> str:
    """sha256 de un archivo en streaming.

    Args:
        path: Archivo existente.

    Returns:
        Hex digest de 64 caracteres.
    """
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(_CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def _iter_files(root: Path, directories: Sequence[str]) -> list[Path]:
    """Lista archivos de los directorios dados dentro de ``root``.

    Args:
        root: Raíz resuelta.
        directories: Rutas relativas de directorios.

    Returns:
        Lista ordenada de archivos.

    Raises:
        ValueError: Si un directorio no existe o sale de ``root``.
    """
    found: set[Path] = set()
    for rel_dir in directories:
        start = (root / rel_dir).resolve()
        if not start.is_dir() or not start.is_relative_to(root):
            raise ValueError(f"directorio invalido o inexistente: {rel_dir}")
        for current, dirs, files in os.walk(start):
            dirs[:] = sorted(name for name in dirs if name not in _SKIP_DIRS)
            found.update((Path(current) / name).resolve() for name in sorted(files))
    return sorted(found)


def attestation_digest(files: Mapping[str, object]) -> str:
    """sha256 canónico del mapa de archivos del manifiesto.

    Args:
        files: Mapa ruta -> metadatos.

    Returns:
        Hex digest de 64 caracteres.
    """
    blob = json.dumps(files, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_manifest(root: Path, directories: Sequence[str]) -> dict[str, object]:
    """Construye un manifiesto hasheado de los directorios indicados.

    Args:
        root: Raíz del repo.
        directories: Directorios relativos a hashear (no vacío).

    Returns:
        Dict con scope, files (sha256+tamaño) y digest.

    Raises:
        ValueError: Si no hay directorios o alguno no es válido.
    """
    if not directories:
        raise ValueError("build_manifest requiere al menos un directorio")
    base = root.resolve()
    files = _iter_files(base, directories)
    entries = {
        path.relative_to(base).as_posix(): {"sha256": hash_file(path), "size": path.stat().st_size} for path in files
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "scope": sorted(directories),
        "files": entries,
        "digest": attestation_digest(entries),
    }


def _safe_rel(rel: str) -> bool:
    """Indica si una ruta relativa del manifiesto es segura.

    Args:
        rel: Ruta relativa POSIX.

    Returns:
        True si no es absoluta ni contiene ``..`` o backslashes.
    """
    path = Path(rel)
    return bool(rel.strip()) and not path.is_absolute() and ".." not in path.parts and "\\" not in rel


def _verify_entry(base: Path, rel: str, meta: object) -> list[str]:
    """Verifica un archivo del manifiesto contra su hash.

    Args:
        base: Raíz resuelta.
        rel: Ruta relativa.
        meta: Metadatos esperados.

    Returns:
        Lista de incidencias para esa entrada.
    """
    if not _safe_rel(rel) or not isinstance(meta, Mapping):
        return [f"entrada invalida: {rel!r}"]
    path = base / rel
    if not path.is_file():
        return [f"faltante: {rel}"]
    if hash_file(path) != str(meta.get("sha256", "")):
        return [f"modificado: {rel}"]
    return []


def verify_manifest(root: Path, manifest: Mapping[str, object]) -> list[str]:
    """Verifica integridad de los archivos y del digest del manifiesto.

    Args:
        root: Raíz del repo.
        manifest: Dict de ``build_manifest``.

    Returns:
        Lista de incidencias (vacía si todo coincide).
    """
    errors: list[str] = []
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version invalido")
    files = manifest.get("files")
    if not isinstance(files, Mapping):
        return [*errors, "files debe ser objeto"]
    if manifest.get("digest") != attestation_digest(files):
        errors.append("digest del manifiesto alterado")
    base = root.resolve()
    for rel, meta in sorted(files.items()):
        errors.extend(_verify_entry(base, rel, meta))
    return errors


def forbidden_binaries(root: Path) -> tuple[str, ...]:
    """Detecta binarios nativos en el árbol (excluyendo dirs ignorados).

    Args:
        root: Raíz a escanear.

    Returns:
        Tupla ordenada de rutas POSIX relativas con extensión binaria.
    """
    base = root.resolve()
    found: list[str] = []
    for current, dirs, files in os.walk(base):
        dirs[:] = sorted(name for name in dirs if name not in _SKIP_DIRS)
        found.extend(
            (Path(current) / name).relative_to(base).as_posix()
            for name in sorted(files)
            if Path(name).suffix.lower() in BINARY_SUFFIXES
        )
    return tuple(sorted(found))


def write_json(data: Mapping[str, object], path: Path) -> Path:
    """Escribe un JSON indentado y determinista.

    Args:
        data: Contenido.
        path: Destino.

    Returns:
        Ruta escrita.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    return path


def load_json(path: Path) -> dict[str, object]:
    """Carga un JSON objeto.

    Args:
        path: Archivo.

    Returns:
        Dict cargado.

    Raises:
        ValueError: Si no se puede leer o no es un objeto.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"WHAT: JSON ilegible | WHY: {exc} | WHERE: load_json") from exc
    if not isinstance(data, dict):
        raise TypeError("WHAT: JSON invalido | WHY: raiz no es objeto | WHERE: load_json")
    return data


__all__ = [
    "BINARY_SUFFIXES",
    "SCHEMA_VERSION",
    "SbomComponent",
    "attestation_digest",
    "build_manifest",
    "build_sbom",
    "forbidden_binaries",
    "hash_file",
    "load_json",
    "verify_manifest",
    "verify_sbom",
    "write_json",
]
