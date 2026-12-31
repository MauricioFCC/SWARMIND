"""DB Migration Engine inspect mixin — scan, detect y stats.

Extraccion mecanica del modulo original
``harness/db/migrate_engine.py`` (sin cambios de logica ni firmas):
scan_imports, detect_format, get_stats, _import_lancedb y _human_size.
"""
from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from harness.db.migrate_discovery import (
    detect_format,
    probe_db,
)

from .constants import _get_current_collections

logger = logging.getLogger("harness.db.migrate_engine")


class _InspectMixin:
    """Mixin con inspeccion de imports, formatos y estadisticas."""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scan_imports(self) -> list[dict[str, Any]]:
        """
        Escanea import_dir en busca de bases LanceDB legacy.

        Usa descubrimiento recursivo de directorios.

        Returns:
            Lista de dicts con: path, name, collections[], estimated_size,
            estimated_size_human.
        """
        imports: list[dict[str, Any]] = []
        import_path = Path(self.import_dir)

        if not import_path.exists():
            logger.debug("Directorio de import no existe: %s", self.import_dir)
            return imports

        return _scan_import_dirs(import_path)

    def detect_format(self, db_path: str) -> dict[str, Any]:
        """
        Inspecciona una base LanceDB y la compara con las colecciones actuales.

        Args:
            db_path: Ruta a la base de datos LanceDB.

        Returns:
            Dict con status, collections, differences.
        """
        current = _get_current_collections()
        return detect_format(db_path, current)

    def _empty_stats(self, path: str, error: str) -> dict[str, Any]:
        """Retorna estadisticas vacias con el error indicado."""
        return {
            "total_chunks": 0,
            "collections": [],
            "size_bytes": 0,
            "size_human": "0 B",
            "last_modified": "",
            "path": path,
            "error": error,
        }

    def _collect_collection_stats(
        self, db: Any, name: str
    ) -> tuple[dict[str, Any], int]:
        """Extrae estadisticas de una coleccion; retorna (info, count)."""
        try:
            tbl = db.open_table(name)
            count = tbl.count_rows()
            last_up = ""
            if count > 0:
                try:
                    last_row = tbl.head(count).to_pylist()[-1]
                    last_up = last_row.get("created_at", "")
                except Exception as _exc:  # noqa: BLE001
                    logger.warning("migrate_engine: %s", _exc)
            return {"name": name, "count": count, "last_updated": last_up}, count
        except Exception as exc:  # noqa: BLE001
            return {"name": name, "count": -1, "error": str(exc)}, 0

    def _disk_size_and_last_modified(
        self, db_path_obj: Path
    ) -> tuple[int, str]:
        """Calcula tamano total en disco y ultima modificacion ISO."""
        files = [f for f in db_path_obj.rglob("*") if f.is_file()]
        size_bytes = sum(f.stat().st_size for f in files)
        mod_times = [f.stat().st_mtime for f in files]
        last_modified = ""
        if mod_times:
            last_modified = datetime.fromtimestamp(
                max(mod_times), tz=UTC
            ).isoformat()
        return size_bytes, last_modified

    def get_stats(self, db_path: str | None = None) -> dict[str, Any]:
        """Estadisticas de una base LanceDB."""
        path = db_path or self.target_dir
        db_path_obj = Path(path)
        if not db_path_obj.exists():
            return self._empty_stats(path, "Base de datos no encontrada")
        lancedb = self._import_lancedb()
        if lancedb is None:
            return self._empty_stats(path, "LanceDB no instalado")
        try:
            db = lancedb.connect(str(db_path_obj))
        except Exception as exc:  # noqa: BLE001
            return self._empty_stats(path, str(exc))
        tables = db.list_tables().tables
        total_chunks = 0
        collections_info: list[dict[str, Any]] = []
        for name in sorted(tables):
            info, count = self._collect_collection_stats(db, name)
            total_chunks += count
            collections_info.append(info)
        size_bytes, last_modified = self._disk_size_and_last_modified(db_path_obj)
        return {
            "total_chunks": total_chunks,
            "collections": collections_info,
            "size_bytes": size_bytes,
            "size_human": self._human_size(size_bytes),
            "last_modified": last_modified,
            "path": str(db_path_obj),
        }

    # ------------------------------------------------------------------
    # Internal — import helpers
    # ------------------------------------------------------------------

    def _import_lancedb(self):
        """Lazy import of lancedb; returns module or None."""
        if self._lancedb_module is None:
            try:
                import lancedb  # type: ignore[import-untyped]
                self._lancedb_module = lancedb
            except ImportError:
                self._lancedb_module = False  # sentinel: already tried
        return self._lancedb_module if self._lancedb_module is not False else None

    # ------------------------------------------------------------------
    # Internal — utilities
    # ------------------------------------------------------------------

    @staticmethod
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


def _scan_import_dirs(import_path: Path) -> list[dict[str, Any]]:
    """Descubre recursivamente las bases LanceDB en subdirectorios de import.

    Args:
        import_path: Directorio de import existente.

    Returns:
        Lista de dicts de metadatos de cada base detectada.
    """
    imports: list[dict[str, Any]] = []
    for entry in sorted(import_path.iterdir()):
        if not entry.is_dir():
            continue
        name = entry.name
        if name.startswith(("_", ".")):
            continue
        info = probe_db(str(entry))
        if info is not None:
            imports.append(info)
            logger.info(
                "Import detectado: %s (%d colecciones)",
                name,
                len(info["collections"]),
            )
    return imports
