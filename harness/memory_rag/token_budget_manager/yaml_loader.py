"""Carga de YAML de configuracion: funcion ``load_yaml``.

Extraido mecanicamente de ``token_budget_manager.py`` (regla AGR < 500
lineas). Sin cambios de logica ni de firmas.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def _ensure_yaml_file(yaml_path: Path) -> None:
    """Verifica que el archivo YAML exista antes de leerlo.

    Args:
        yaml_path: Ruta a verificar.

    Raises:
        FileNotFoundError: Si el archivo no existe.
    """
    if not yaml_path.is_file():
        raise FileNotFoundError(
            f"WHAT: No se encontro el archivo YAML '{yaml_path}'. "
            "WHY: El SSOT de budgets debe existir para cargar configuracion. "
            "WHERE: load_yaml()"
        )


def _safe_load_yaml(yaml_path: Path) -> Any:
    """Lee y parsea un YAML reportando errores con contexto.

    Args:
        yaml_path: Ruta del archivo YAML.

    Returns:
        Contenido parseado del YAML.

    Raises:
        ValueError: Si el YAML esta mal formado.
    """
    try:
        return yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(
            f"WHAT: El YAML '{yaml_path}' esta mal formado ({exc}). "
            "WHY: Un SSOT corrupto degradaria silenciosamente los budgets. "
            "WHERE: load_yaml()"
        ) from exc


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Carga un archivo YAML de configuracion como diccionario plano.

    Args:
        path: Ruta del archivo YAML.

    Returns:
        Contenido del YAML como dict.

    Raises:
        FileNotFoundError: Si el archivo no existe.
        TypeError: Si la raiz no es un mapping.
        ValueError: Si el YAML esta mal formado.
    """
    yaml_path = Path(path)
    _ensure_yaml_file(yaml_path)
    data = _safe_load_yaml(yaml_path)
    if not isinstance(data, dict):
        raise TypeError(
            f"WHAT: El YAML '{yaml_path}' no contiene un mapping en la raiz "
            f"(tipo: {type(data).__name__}). "
            "WHY: El SSOT de budgets debe ser un dict de secciones. "
            "WHERE: load_yaml()"
        )
    return data
