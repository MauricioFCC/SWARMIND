"""Destinos de I/O de los artefactos derivados de la SSOT local.

WHAT: resuelve el mapa ``destino -> contenido`` y ejecuta los checks y la
escritura idempotente de los archivos derivados (llama-swap y opencode).
WHY: concentra el I/O de ``build/check/write_targets`` sin mezclarlo con el
render puro ni con la validacion de la SSOT.
WHERE: submodulo de ``harness/model_router/local_models.py`` (fachada).
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from harness.model_router.local_models_render import (
    dump_opencode_document,
    merge_opencode_document,
    render_llama_swap,
    render_opencode_provider,
)
from harness.model_router.local_models_types import LocalModelsConfig

# ---------------------------------------------------------------------------
# Destinos (I/O de los artefactos derivados)
# ---------------------------------------------------------------------------


def build_targets(
    config: LocalModelsConfig, swap_path: Path, repo_path: Path, global_path: Path
) -> dict[Path, str]:
    """Resuelve el mapa ``destino -> contenido`` derivado de la SSOT.

    Args:
        config: SSOT validada.
        swap_path: Destino del YAML de llama-swap.
        repo_path: Destino del ``.opencode/opencode.json`` del repo.
        global_path: Destino del ``opencode.jsonc`` global del usuario.

    Returns:
        Dict ordenado destino -> texto esperado.
    """
    rendered = render_opencode_provider(config)
    return {
        swap_path: render_llama_swap(config),
        repo_path: _render_opencode_file(repo_path, rendered),
        global_path: _render_opencode_file(global_path, rendered),
    }


def _render_opencode_file(path: Path, rendered: Mapping[str, Any]) -> str:
    """Renderiza el documento de opencode fusionado con el archivo existente."""
    return dump_opencode_document(merge_opencode_document(_load_opencode_file(path), rendered))


def _load_opencode_file(path: Path) -> dict[str, Any]:
    """Carga un documento de opencode (``{}`` si no existe o no es JSON objeto).

    Raises:
        ValueError: Si el archivo existe pero no se puede leer (WHAT+WHY+WHERE).
    """
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"WHAT: no se pudo leer {path} ({exc}). "
            "WHY: la config de opencode debe ser JSON valido. "
            f"WHERE: local_models._load_opencode_file ({path})"
        ) from exc
    return data if isinstance(data, dict) else {}


def check_targets(targets: Mapping[Path, str]) -> list[str]:
    """Inconsistencias entre el render y disco (vacio = sincronizado).

    Args:
        targets: Mapa destino -> contenido esperado.

    Returns:
        Lista de mensajes ``AUSENTE``/``DESINCRONIZADO``; vacia si todo coincide.
    """
    mismatches: list[str] = []
    for path, expected in targets.items():
        if not path.exists():
            mismatches.append(f"AUSENTE: {path}")
            continue
        if path.read_text(encoding="utf-8") != expected:
            mismatches.append(f"DESINCRONIZADO: {path}")
    return mismatches


def write_targets(targets: Mapping[Path, str]) -> list[Path]:
    """Escribe los destinos (creando directorios padre) con fin de linea LF.

    Args:
        targets: Mapa destino -> contenido a escribir. El contenido debe usar
            ``\\n`` (se escribe con ``newline="\\n"`` para no introducir CRLF).

    Returns:
        Lista de rutas escritas, en orden de iteracion.
    """
    written: list[Path] = []
    for path, content in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8", newline="\n")
        written.append(path)
    return written
