"""
DB Migration Discovery — Descubrimiento recursivo de colecciones y schemas.

Extraído de migrate_db.py para separar concerns.

Patrón RECURSIVO:
  - discover_collections_recursive(): descubre colecciones LanceDB recursivamente
  - detect_format(): compara schemas entre versiones
  - probe_db(): inspecciona una base de datos
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Recursive discovery
# ---------------------------------------------------------------------------


def discover_collections_recursive(db_path: str) -> list[str]:
    """
    Descubre colecciones LanceDB recursivamente.

    Args:
        db_path: Ruta a la base de datos LanceDB

    Returns:
        Lista de nombres de colecciones
    """
    lancedb = _try_import_lancedb()
    if lancedb is None:
        return []

    try:
        db = lancedb.connect(db_path)
        return list(db.list_tables().tables)
    except Exception:  # noqa: BLE001
        return []


def _try_import_lancedb():
    """Safely attempt to import lancedb; return None on failure."""
    try:
        import lancedb  # type: ignore[import-untyped]
        return lancedb
    except ImportError as exc:
        logger.debug(
            "migrate_discovery: WHAT=lancedb no disponible; WHY=%s; "
            "WHERE=_try_import_lancedb",
            exc,
        )
        return None


# ---------------------------------------------------------------------------
# Format detection
# ---------------------------------------------------------------------------


def detect_format(
    db_path: str,
    current_collections: dict[str, Any],
) -> dict[str, Any]:
    """
    Inspecciona una base LanceDB y la compara con las colecciones actuales.

    Args:
        db_path: Ruta a la base de datos LanceDB
        current_collections: Dict de colecciones actuales (DEFAULT_COLLECTIONS)

    Returns:
        Dict con status, collections, differences
    """
    result = _base_format_result()
    lancedb = _try_import_lancedb()
    if lancedb is None:
        return _unknown_format("LanceDB no instalado")
    try:
        db = lancedb.connect(db_path)
    except Exception as exc:  # noqa: BLE001
        return _unknown_format(f"No se pudo abrir la BD: {exc}")
    old_tables = set(db.list_tables().tables)
    new_tables = set(current_collections.keys())
    result["collections"] = sorted(old_tables)
    _compare_removed(result, old_tables, new_tables)
    _check_shared_tables(result, db, old_tables & new_tables)
    _compare_new(result, new_tables, old_tables)
    return result


def _base_format_result() -> dict[str, Any]:
    """Resultado inicial de comparacion de formato.

    Returns:
        Dict con status ``compatible`` y listas vacias.
    """
    return {"status": "compatible", "collections": [], "differences": []}


def _unknown_format(reason: str) -> dict[str, Any]:
    """Resultado de comparacion cuando el formato no se puede determinar.

    Args:
        reason: Motivo legible de la indeterminacion.

    Returns:
        Dict con status ``unknown`` y la diferencia indicada.
    """
    return {"status": "unknown", "collections": [], "differences": [reason]}


def _compare_removed(
    result: dict[str, Any], old_tables: set[str], new_tables: set[str]
) -> None:
    """Registra colecciones obsoletas respecto al schema actual.

    Args:
        result: Dict de resultado a mutar.
        old_tables: Colecciones presentes en la BD.
        new_tables: Colecciones del schema actual.
    """
    removed = old_tables - new_tables
    if removed:
        result["differences"].append(
            "Colecciones obsoletas (ya no existen en schema actual): "
            f"{', '.join(sorted(removed))}"
        )
        result["status"] = "needs_migration"


def _check_shared_tables(result: dict[str, Any], db: Any, shared: set[str]) -> None:
    """Verifica que las colecciones compartidas se puedan leer.

    Args:
        result: Dict de resultado a mutar.
        db: Conexion LanceDB abierta.
        shared: Nombres de colecciones en ambos schemas.
    """
    for name in sorted(shared):
        try:
            tbl = db.open_table(name)
            _ = tbl.head(1).to_pylist()
        except Exception as exc:  # noqa: BLE001
            result["differences"].append(f"'{name}': error al leer datos: {exc}")
            result["status"] = "unknown"


def _compare_new(
    result: dict[str, Any], new_tables: set[str], old_tables: set[str]
) -> None:
    """Registra colecciones nuevas que no existian en la BD.

    Args:
        result: Dict de resultado a mutar.
        new_tables: Colecciones del schema actual.
        old_tables: Colecciones presentes en la BD.
    """
    new_only = new_tables - old_tables
    if new_only:
        result["differences"].append(
            f"Nuevas colecciones a crear: {', '.join(sorted(new_only))}"
        )


# ---------------------------------------------------------------------------
# DB probing
# ---------------------------------------------------------------------------


def probe_db(path: str) -> dict[str, Any] | None:
    """
    Intenta abrir path como base LanceDB.
    Si tiene tablas, devuelve metadatos; si no, None.
    """
    lancedb = _try_import_lancedb()
    if lancedb is None:
        return None

    try:
        db = lancedb.connect(path)
        tables = db.list_tables().tables
        if not tables:
            return None
        return _probe_metadata(path, tables)
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "migrate_discovery: WHAT=no se pudo inspeccionar la BD; WHY=%s; "
            "WHERE=probe_db; path=%s",
            exc,
            path,
        )
        return None


def _probe_metadata(path: str, tables: list[str]) -> dict[str, Any]:
    """Construye los metadatos de una base LanceDB abierta.

    Args:
        path: Ruta de la base de datos.
        tables: Nombres de tablas detectadas.

    Returns:
        Dict con ruta, nombre, colecciones y tamano estimado.
    """
    size = sum(f.stat().st_size for f in Path(path).rglob("*") if f.is_file())
    return {
        "path": path,
        "name": Path(path).name,
        "collections": tables,
        "estimated_size": size,
        "estimated_size_human": _human_size(size),
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _human_size(size_bytes: int) -> str:
    """Formatea bytes a representacion legible."""
    if size_bytes == 0:
        return "0 B"
    units = ("B", "KB", "MB", "GB")
    size = float(size_bytes)
    for unit in units:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"
