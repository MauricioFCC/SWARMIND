"""harness_card.py — Harness Card (HARNESS.json) versionado por run (SP-01).

WHAT: identifica el par modelo-harness de un run: versión del harness y del
repo, 8 componentes en 3 bandas (cognitive/control/assurance), digest de skills,
límites de modelo, servidores MCP y journal de mutaciones intra-run.

WHY: sin disclosure no se puede comparar un resultado entre runs (el harness
cambia entre releases y, si el agente edita skills/config, dentro del run).
arXiv:2605.23950, 2610.40917, 2605.12131.

WHERE: `scripts/harness_card.py`; research
`docs/research/frontier-2026-12-18-harness-evidence.md`.

Coste: O(1) por tarjeta + O(|skills|) para el digest; sin red.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tomllib
from dataclasses import asdict, dataclass, replace
from datetime import UTC, datetime
from itertools import starmap
from pathlib import Path

#: Versión del formato de la tarjeta.
SCHEMA_VERSION = 1

#: Bandas del harness (arXiv:2610.40917).
BANDS: tuple[str, ...] = ("cognitive", "control", "assurance")

#: Los 8 componentes (nombre, banda, artefacto que los evidencia).
COMPONENTS: tuple[tuple[str, str, str], ...] = (
    ("orchestration", "cognitive", "harness/orchestrator/"),
    ("context", "cognitive", "harness/context/"),
    ("tools", "cognitive", "harness/run_commands/"),
    ("knowledge", "cognitive", "harness/memory_rag/"),
    ("sandbox", "control", "harness/security/"),
    ("permissions", "control", "harness/guardrails/"),
    ("verification", "assurance", "scripts/xtask.py"),
    ("runtime", "assurance", "harness/observability/"),
)

_SHA_RE = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Component:
    """Componente del harness.

    Args:
        name: Nombre estable.
        band: Banda (cognitive/control/assurance).
        artifact: Ruta que lo evidencia.
    """

    name: str
    band: str
    artifact: str


@dataclass(frozen=True)
class Mutation:
    """Mutación intra-run de un artefacto (skill, config, tool).

    Args:
        target: Identificador del artefacto.
        before_sha: Hash antes.
        after_sha: Hash después.
        at: ISO 8601 del cambio.
    """

    target: str
    before_sha: str
    after_sha: str
    at: str


@dataclass(frozen=True)
class HarnessCard:
    """Tarjeta del run.

    Args:
        schema_version: Versión del formato.
        card_id: sha256 del contenido base (sin mutaciones).
        repo_commit: Commit del repo si se conoce.
        harness_version: Versión del harness.
        model: Modelo usado.
        components: 8 componentes.
        skills_digest: sha256 de los SKILL.md ordenados.
        limits: Límites explícitos del modelo (context_window, max_tokens...).
        mcp_servers: Servidores MCP activos.
        mutations: Journal de mutaciones intra-run.
    """

    schema_version: int
    card_id: str
    repo_commit: str
    harness_version: str
    model: str
    components: tuple[Component, ...]
    skills_digest: str
    limits: dict[str, int]
    mcp_servers: tuple[str, ...]
    mutations: tuple[Mutation, ...] = ()

    def to_dict(self) -> dict[str, object]:
        """Serializa la tarjeta.

        Returns:
            Dict JSON-ready.
        """
        data = asdict(self)
        data["limits"] = dict(self.limits)
        data["components"] = list(data["components"])
        data["mcp_servers"] = list(self.mcp_servers)
        data["mutations"] = list(data["mutations"])
        return data


def _sha_file(path: Path) -> str:
    """sha256 de un archivo (o de vacío si no existe).

    Args:
        path: Archivo.

    Returns:
        Hex digest.
    """
    h = hashlib.sha256()
    if path.is_file():
        h.update(path.read_bytes())
    return h.hexdigest()


def _skills_digest(root: Path) -> str:
    """Digest combinado de todas las skills (orden estable).

    Args:
        root: Raíz del repo.

    Returns:
        sha256 de los SKILL.md ordenados.
    """
    h = hashlib.sha256()
    skills = root / ".opencode" / "skills"
    for skill in sorted(skills.glob("*/SKILL.md")):
        h.update(skill.relative_to(root).as_posix().encode("utf-8"))
        h.update(skill.read_bytes())
    return h.hexdigest()


def _git_commit(root: Path) -> str:
    """Commit corto del repo si hay git; cadena vacía si no.

    Args:
        root: Raíz del repo.

    Returns:
        Commit corto o "".
    """
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def _pyproject_version(root: Path) -> str:
    """Versión del pyproject si existe.

    Args:
        root: Raíz del repo.

    Returns:
        Versión o "0.0.0".
    """
    path = root / "pyproject.toml"
    if not path.is_file():
        return "0.0.0"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "0.0.0"
    return str(data.get("project", {}).get("version", "0.0.0"))


def _base_payload(card: HarnessCard) -> dict[str, object]:
    """Campos que definen la identidad de la tarjeta.

    Args:
        card: Tarjeta.

    Returns:
        Dict canónico sin mutaciones.
    """
    data = card.to_dict()
    data.pop("card_id", None)
    data.pop("mutations", None)
    return data


def compute_card_id(card: HarnessCard) -> str:
    """sha256 del contenido base (sin mutaciones).

    Args:
        card: Tarjeta.

    Returns:
        Hex digest de 64 caracteres.
    """
    blob = json.dumps(_base_payload(card), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _new_card(
    base: Path,
    model: str,
    repo_commit: str,
    harness_version: str,
    limits: dict[str, int] | None,
    mcp_servers: tuple[str, ...] | list[str],
) -> HarnessCard:
    """Crea la tarjeta con card_id vacío.
    Args:
        base: Raíz del repo.
        model: Modelo.
        repo_commit: Commit.
        harness_version: Versión.
        limits: Límites del modelo.
        mcp_servers: Servidores MCP.
    Returns:
        ``HarnessCard`` sin ``card_id``.
    """
    return HarnessCard(
        schema_version=SCHEMA_VERSION,
        card_id="",
        repo_commit=repo_commit or _git_commit(base),
        harness_version=harness_version or _pyproject_version(base),
        model=model,
        components=tuple(starmap(Component, COMPONENTS)),
        skills_digest=_skills_digest(base),
        limits=dict(limits or {}),
        mcp_servers=tuple(mcp_servers),
    )


def build_card(
    model: str,
    *,
    repo_commit: str = "",
    harness_version: str = "",
    limits: dict[str, int] | None = None,
    mcp_servers: tuple[str, ...] | list[str] = (),
    root: Path | None = None,
) -> HarnessCard:
    """Construye la tarjeta del run.

    Args:
        model: Modelo usado.
        repo_commit: Commit (vacío = detectar con git).
        harness_version: Versión (vacía = leer de pyproject).
        limits: Límites explícitos del modelo.
        mcp_servers: Servidores MCP.
        root: Raíz del repo.

    Returns:
        ``HarnessCard`` con ``card_id`` calculado.
    """
    base = root or Path(__file__).resolve().parents[2]
    card = _new_card(base, model, repo_commit, harness_version, limits, mcp_servers)
    return replace(card, card_id=compute_card_id(card))


def add_mutation(
    card: HarnessCard,
    target: str,
    before_sha: str,
    after_sha: str,
    at: str | None = None,
) -> HarnessCard:
    """Añade una mutación al journal (no cambia ``card_id``).

    Args:
        card: Tarjeta.
        target: Artefacto mutado.
        before_sha: Hash antes.
        after_sha: Hash después.
        at: Timestamp ISO (por defecto ahora).

    Returns:
        Nueva tarjeta con la mutación.
    """
    stamp = at or datetime.now(UTC).isoformat()
    entry = Mutation(target=target, before_sha=before_sha, after_sha=after_sha, at=stamp)
    return replace(card, mutations=(*card.mutations, entry))


def _check_components(value: object) -> list[str]:
    """Valida los componentes declarados.

    Args:
        value: Lista cruda.

    Returns:
        Errores encontrados.
    """
    if not isinstance(value, list) or len(value) != len(COMPONENTS):
        return ["components: se esperaban 8"]
    errors: list[str] = []
    for item in value:
        if not isinstance(item, dict):
            errors.append("components: item no es objeto")
            continue
        if item.get("band") not in set(BANDS):
            errors.append(f"components: banda invalida {item.get('band')!r}")
        errors.extend(
            f"components: falta {key}"
            for key in ("name", "artifact")
            if not isinstance(item.get(key), str) or not item.get(key)
        )
    return errors


def _verify_identity(data: dict[str, object]) -> list[str]:
    """Valida los campos de identidad de la tarjeta.

    Args:
        data: Dict de la tarjeta.

    Returns:
        Errores encontrados.
    """
    errors: list[str] = []
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version invalido")
    errors.extend(
        f"{key}: debe ser string"
        for key in ("model", "repo_commit", "harness_version")
        if not isinstance(data.get(key), str)
    )
    errors.extend(
        f"{key}: sha256 invalido"
        for key in ("card_id", "skills_digest")
        if not isinstance(data.get(key), str) or not _SHA_RE.match(str(data.get(key)))
    )
    return errors


def _verify_collections(data: dict[str, object]) -> list[str]:
    """Valida componentes, límites, MCP y mutaciones.

    Args:
        data: Dict de la tarjeta.

    Returns:
        Errores encontrados.
    """
    errors: list[str] = list(_check_components(data.get("components")))
    limits = data.get("limits")
    if not isinstance(limits, dict) or not all(
        isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool) for k, v in limits.items()
    ):
        errors.append("limits: debe ser dict[str,int]")
    servers = data.get("mcp_servers")
    if not isinstance(servers, list) or not all(isinstance(s, str) for s in servers):
        errors.append("mcp_servers: debe ser lista de strings")
    mutations = data.get("mutations", [])
    if not isinstance(mutations, list):
        errors.append("mutations: debe ser lista")
        return errors
    errors.extend(
        "mutations: entrada incompleta"
        for item in mutations
        if not isinstance(item, dict) or not {"target", "before_sha", "after_sha", "at"} <= set(item)
    )
    return errors


def verify_card(data: object) -> list[str]:
    """Valida una tarjeta dict contra el schema.

    Args:
        data: Dict cargado de HARNESS.json.

    Returns:
        Lista de errores (vacía si es válida).
    """
    if not isinstance(data, dict):
        return ["raiz: no es objeto"]
    return _verify_identity(data) + _verify_collections(data)


def write_card(card: HarnessCard, path: Path) -> Path:
    """Escribe la tarjeta como JSON.

    Args:
        card: Tarjeta.
        path: Destino.

    Returns:
        Ruta escrita.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(card.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def load_card(path: Path) -> HarnessCard:
    """Carga y valida una tarjeta.

    Args:
        path: Archivo JSON.

    Returns:
        Tarjeta reconstruida.

    Raises:
        ValueError: Si el archivo no cumple el schema.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = verify_card(data)
    if errors:
        raise ValueError(f"WHAT: HARNESS.json invalido | WHY: {errors} | WHERE: load_card")
    return HarnessCard(
        schema_version=int(data["schema_version"]),
        card_id=str(data["card_id"]),
        repo_commit=str(data["repo_commit"]),
        harness_version=str(data["harness_version"]),
        model=str(data["model"]),
        components=tuple(Component(**item) for item in data["components"]),
        skills_digest=str(data["skills_digest"]),
        limits={str(k): int(v) for k, v in data["limits"].items()},
        mcp_servers=tuple(str(s) for s in data["mcp_servers"]),
        mutations=tuple(Mutation(**item) for item in data.get("mutations", [])),
    )


__all__ = [
    "BANDS",
    "COMPONENTS",
    "SCHEMA_VERSION",
    "Component",
    "HarnessCard",
    "Mutation",
    "add_mutation",
    "build_card",
    "compute_card_id",
    "load_card",
    "verify_card",
    "write_card",
]
