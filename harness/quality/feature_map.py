"""feature_map.py — Mapa de features ejecutable y evidencia estructurada.

WHAT: describe cada feature de SWARMIND como un comando reproducible y ejecuta
el mapa para producir evidencia (`exit_code`, `stdout_sha256`, `duration_ms`) en
vez de afirmaciones en prosa.

WHY: charla *All Code Is Slop* (Lauren Tan, 2026): el agente necesita saber
**qué feature ejercitar** y dejar una prueba que otro pueda inspeccionar (feature
map + driver + artifacts). Es la capa de verificación en runtime de la pirámide
de confianza.

WHERE: `scripts/feature_check.py` (CLI); la evidencia se puede adjuntar al
paquete de revisión ciega (`harness/validation/blind_review.py`).
Research: `docs/research/frontier-2026-12-08-slop-quality.md`.

Coste: O(1) por feature (más el coste del comando); sin dependencias nuevas.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

#: Runner inyectable: (comando, cwd) -> (exit_code, stdout, duración_ms).
Runner = Callable[[tuple[str, ...], Path | None], tuple[int, str, int]]

#: Timeout por defecto de un comando del mapa.
DEFAULT_TIMEOUT_S = 300


@dataclass(frozen=True)
class Feature:
    """Feature verificable de SWARMIND.

    Args:
        id: Identificador único (kebab-case).
        description: Qué se verifica y por qué importa.
        command: Comando reproducible (argv).
        expected_exit: Código de salida esperado.

    Raises:
        ValueError: Si el id o el comando están vacíos.
    """

    id: str
    description: str
    command: tuple[str, ...]
    expected_exit: int = 0

    def __post_init__(self) -> None:
        """Valida id y comando (fail-fast tipado)."""
        if not self.id.strip():
            raise ValueError("WHAT: feature sin id | WHY: no se puede citar | WHERE: Feature.__post_init__")
        if not self.command:
            raise ValueError(
                f"WHAT: feature {self.id!r} sin comando | WHY: no hay nada que ejecutar | WHERE: Feature.__post_init__"
            )


@dataclass(frozen=True)
class EvidenceBundle:
    """Evidencia de una ejecución de feature.

    Args:
        feature_id: Feature ejecutada.
        command: Comando ejecutado.
        exit_code: Código de salida real.
        ok: True si coincide con el esperado.
        stdout_sha256: Hash del stdout (prueba de contenido).
        duration_ms: Duración medida.
    """

    feature_id: str
    command: tuple[str, ...]
    exit_code: int
    ok: bool
    stdout_sha256: str
    duration_ms: int


def _sha256(text: str) -> str:
    """Hash SHA-256 de un texto.

    Args:
        text: Texto a hashear.

    Returns:
        Hex digest.
    """
    return hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()


def _default_runner(command: tuple[str, ...], cwd: Path | None) -> tuple[int, str, int]:
    """Ejecuta un comando con subprocess y mide duración.

    Args:
        command: argv a ejecutar.
        cwd: Directorio de trabajo (None = actual).

    Returns:
        ``(exit_code, stdout, duracion_ms)``; exit 127 si el comando no existe.
    """
    started = time.perf_counter()
    try:
        result = subprocess.run(
            list(command),
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=DEFAULT_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return 127, "", int((time.perf_counter() - started) * 1000)
    return (
        result.returncode,
        result.stdout,
        int((time.perf_counter() - started) * 1000),
    )


def run_feature(
    feature: Feature,
    runner: Runner | None = None,
    cwd: Path | None = None,
) -> EvidenceBundle:
    """Ejecuta una feature y devuelve su evidencia.

    Args:
        feature: Feature a ejecutar.
        runner: Runner inyectable (tests); None usa subprocess.
        cwd: Directorio de trabajo.

    Returns:
        ``EvidenceBundle`` con ``ok`` calculado contra ``expected_exit``.
    """
    exit_code, stdout, duration_ms = (runner or _default_runner)(feature.command, cwd)
    return EvidenceBundle(
        feature_id=feature.id,
        command=feature.command,
        exit_code=exit_code,
        ok=exit_code == feature.expected_exit,
        stdout_sha256=_sha256(stdout),
        duration_ms=duration_ms,
    )


def find_feature(features: Sequence[Feature], feature_id: str) -> Feature | None:
    """Busca una feature por id.

    Args:
        features: Features disponibles.
        feature_id: Id buscado.

    Returns:
        La feature o ``None`` si no existe.
    """
    return next((feature for feature in features if feature.id == feature_id), None)


def _read_map(source: Path) -> list[object]:
    """Lee el JSON del mapa y devuelve la lista cruda de features.

    Args:
        source: Ruta del JSON.

    Returns:
        Lista cruda de features.

    Raises:
        ValueError: Si no es legible, no es JSON, no es dict o está vacío.
    """
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(f"WHAT: no se pudo leer {source} | WHY: {exc} | WHERE: load_feature_map") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"WHAT: JSON invalido en {source} | WHY: {exc} | WHERE: load_feature_map") from exc
    raw_features = data.get("features") if isinstance(data, dict) else None
    if not isinstance(raw_features, list) or not raw_features:
        raise ValueError(
            f"WHAT: mapa sin features en {source} | "
            "WHY: se esperaba {'features': [...]} no vacio | WHERE: load_feature_map"
        )
    return raw_features


def _parse_feature(item: object, seen: set[str]) -> Feature:
    """Convierte un item crudo del mapa en una Feature validada.

    Args:
        item: Item crudo (debe ser dict).
        seen: Ids ya vistos (se actualiza).

    Returns:
        Feature validada.

    Raises:
        TypeError: Si el item no es un objeto.
        ValueError: Si el id está duplicado o falta el comando.
    """
    if not isinstance(item, dict):
        raise TypeError("WHAT: feature no es objeto | WHY: formato invalido | WHERE: load_feature_map")
    feature = Feature(
        id=str(item.get("id", "")),
        description=str(item.get("description", "")),
        command=tuple(str(part) for part in item.get("command", ())),
        expected_exit=int(item.get("expected_exit", 0)),
    )
    if feature.id in seen:
        raise ValueError(f"WHAT: id duplicado {feature.id!r} | WHY: ambiguedad | WHERE: load_feature_map")
    seen.add(feature.id)
    return feature


def load_feature_map(path: str | Path) -> tuple[Feature, ...]:
    """Carga y valida un mapa de features desde JSON.

    Formato: ``{"features": [{"id", "description", "command", "expected_exit"?}]}``.

    Args:
        path: Ruta del JSON.

    Returns:
        Features validadas.

    Raises:
        ValueError: Si el archivo no es legible/JSON, está vacío, hay ids
            duplicados o comandos vacíos (WHAT/WHY/WHERE).
    """
    source = Path(path)
    raw_features = _read_map(source)
    seen: set[str] = set()
    return tuple(_parse_feature(item, seen) for item in raw_features)


def default_feature_map() -> tuple[Feature, ...]:
    """Mapa por defecto: features de solo lectura del harness.

    Returns:
        Features verificables sin efectos secundarios.
    """
    python = sys.executable
    return (
        Feature(
            id="verify-setup",
            description="Harness global + memoria central + paridad de version",
            command=(python, "scripts/verify_swarmind_setup.py", "--quiet"),
        ),
        Feature(
            id="self-update-check",
            description="Estado del repo frente al remoto (sin aplicar)",
            command=(python, "scripts/self_update.py", "--check"),
        ),
        Feature(
            id="docs-gate",
            description="Indice de docs sin drift",
            command=(python, "scripts/xtask.py", "check", "--only", "docs-index"),
        ),
        Feature(
            id="blind-review-help",
            description="CLI de revision ciega disponible",
            command=(python, "scripts/blind_review.py", "--help"),
        ),
    )


def _display_command(command: tuple[str, ...]) -> str:
    """Comando legible sin rutas absolutas del intérprete.

    Args:
        command: argv ejecutado.

    Returns:
        Comando con el ejecutable reducido a su nombre base.
    """
    head = command[0].replace("\\", "/").rsplit("/", 1)[-1] if command else ""
    return " ".join((head, *command[1:]))


def render_evidence(bundles: Sequence[EvidenceBundle]) -> str:
    """Renderiza la evidencia como markdown determinista.

    Args:
        bundles: Evidencia a renderizar (se ordena por ``feature_id``).

    Returns:
        Markdown sin fecha, hora, host ni rutas personales (revisión ciega).
    """
    lines = [
        "# Evidencia de features",
        "",
        "| Feature | Comando | Exit | OK | sha256(stdout) | ms |",
        "|---|---|---|---|---|---|",
    ]
    for bundle in sorted(bundles, key=lambda item: item.feature_id):
        command = _display_command(bundle.command)
        status = "PASS" if bundle.ok else "FAIL"
        lines.append(
            f"| {bundle.feature_id} | `{command}` | {bundle.exit_code} | {status} "
            f"| `{bundle.stdout_sha256[:12]}` | {bundle.duration_ms} |"
        )
    lines.append("")
    return "\n".join(lines)


__all__ = [
    "DEFAULT_TIMEOUT_S",
    "EvidenceBundle",
    "Feature",
    "Runner",
    "default_feature_map",
    "find_feature",
    "load_feature_map",
    "render_evidence",
    "run_feature",
]
