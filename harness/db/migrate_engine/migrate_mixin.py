"""DB Migration Engine migrate mixin — migracion, rollback y archivo.

Extraccion mecanica del modulo original
``harness/db/migrate_engine.py`` (sin cambios de logica ni firmas):
migrate, rollback, _backup_import, _archive_old_collection,
_migrate_collection y _reconstruct_metadata.
"""
from __future__ import annotations

import json
import logging
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from harness.memory_rag.lance_migration import (
    adapt_vector,
)

from .constants import _get_current_collections

logger = logging.getLogger("harness.db.migrate_engine")

#: Columnas estandar de LanceDB que no se incorporan a la metadata.
_STANDARD_COLS = {"id", "vector", "metadata", "created_at"}


class _MigrateMixin:
    """Mixin con el pipeline de migracion, rollback y archivo."""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def _new_migration_result(self) -> dict[str, Any]:
        """Inicializa el diccionario de resultado de una migracion."""
        return {
            "migrated_collections": [],
            "skipped": [],
            "errors": [],
            "created": [],
            "backup_path": None,
        }

    def _backup_before_migration(
        self, import_path: str, result: dict[str, Any]
    ) -> None:
        """Crea el backup automatico y registra la ruta en el resultado."""
        backup_path = self._backup_import(import_path)
        if backup_path:
            result["backup_path"] = backup_path
            logger.info("Backup creado en: %s", backup_path)
        else:
            logger.warning("No se pudo crear backup automatico")

    def _connect_source_db(
        self, lancedb: Any, import_path: str, result: dict[str, Any]
    ) -> Any | None:
        """Conecta la BD origen; en error registra en result y retorna None."""
        try:
            return lancedb.connect(import_path)
        except Exception as exc:  # noqa: BLE001
            result["errors"].append(
                f"No se pudo abrir BD origen '{import_path}': {exc}"
            )
            return None

    def _migrate_shared_collections(
        self,
        old_db: Any,
        target_store: Any,
        shared: set[str],
        result: dict[str, Any],
    ) -> None:
        """Migra cada coleccion compartida registrando resultados y errores."""
        for name in sorted(shared):
            try:
                count = self._migrate_collection(
                    old_db=old_db,
                    target_store=target_store,
                    collection_name=name,
                )
                result["migrated_collections"].append(f"{name} ({count} registros)")
                logger.info("Migrada '%s': %d registros", name, count)
            except Exception as exc:
                result["errors"].append(f"{name}: {exc}")
                logger.exception("Error migrando '%s'", name)

    def _create_new_collections(
        self, target_store: Any, new_names: set[str], result: dict[str, Any]
    ) -> None:
        """Crea las colecciones nuevas del schema actual."""
        for name in sorted(new_names):
            try:
                target_store.create_collection(name)
                result["created"].append(name)
                logger.info("Creada coleccion nueva: '%s'", name)
            except Exception as exc:  # noqa: BLE001
                result["errors"].append(f"Error creando '{name}': {exc}")

    def _archive_obsolete_collections(
        self, old_db: Any, obsolete: set[str], result: dict[str, Any]
    ) -> None:
        """Archiva las colecciones obsoletas que ya no existen en el schema."""
        for name in sorted(obsolete):
            try:
                archive_path = self._archive_old_collection(old_db, name)
                result["skipped"].append(f"{name} -> archivada")
                logger.warning(
                    "Coleccion '%s' archivada en %s (ya no existe en schema nuevo)",
                    name, archive_path,
                )
            except Exception as exc:  # noqa: BLE001
                result["errors"].append(f"Error archivando '{name}': {exc}")

    def migrate(
        self,
        import_path: str,
        target_path: str | None = None,
    ) -> dict[str, Any]:
        """Migra una base de datos desde import_path hacia target_path."""
        target = target_path or self.target_dir
        result = self._new_migration_result()
        lancedb = self._import_lancedb()
        if lancedb is None:
            result["errors"].append("LanceDB no esta instalado. pip install lancedb")
            return result
        self._backup_before_migration(import_path, result)
        current = _get_current_collections()
        old_db = self._connect_source_db(lancedb, import_path, result)
        if old_db is None:
            return result
        old_tables = set(old_db.list_tables().tables)
        new_tables = set(current.keys())
        from harness.memory_rag.lance_vector_store import LanceVectorStore
        target_store = LanceVectorStore(target)
        shared = old_tables & new_tables
        if not shared:
            logger.info("No hay colecciones compartidas entre origen y destino.")
        self._migrate_shared_collections(old_db, target_store, shared, result)
        self._create_new_collections(target_store, new_tables - old_tables, result)
        self._archive_obsolete_collections(old_db, old_tables - new_tables, result)
        return result

    def rollback(self, backup_path: str) -> bool:
        """
        Restaura una base de datos desde un backup previo a migracion.

        Args:
            backup_path: Ruta al directorio _backup_<timestamp>/.

        Returns:
            True si se restauro correctamente.
        """
        backup = Path(backup_path)
        if not backup.exists():
            logger.error("Backup no encontrado: %s", backup_path)
            return False

        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        restore_name = f"_restored_{timestamp}"
        restore_path = backup.parent / restore_name

        try:
            shutil.copytree(str(backup), str(restore_path))
            logger.info("Backup restaurado en: %s", restore_path)
            return True
        except Exception as exc:  # noqa: BLE001
            logger.error("Error restaurando backup: %s", exc)
            return False

    # ------------------------------------------------------------------
    # Internal — backup / archive
    # ------------------------------------------------------------------

    def _backup_import(self, import_path: str) -> str | None:
        """Copia import_path a _backup_<timestamp>/."""
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        backup_dir = str(Path(import_path).parent / f"_backup_{timestamp}")
        try:
            shutil.copytree(import_path, backup_dir)
            return backup_dir
        except Exception as exc:  # noqa: BLE001
            logger.error("Error creando backup: %s", exc)
            return None

    def _archive_old_collection(self, old_db: Any, collection_name: str) -> str:
        """
        Archiva una coleccion que ya no existe en el schema nuevo.
        Lee todos sus datos y los guarda como JSON en _archived/.
        """
        Path(self.archive_dir).mkdir(parents=True, exist_ok=True)
        tbl = old_db.open_table(collection_name)
        row_count = tbl.count_rows()
        data = tbl.head(row_count).to_pylist() if row_count > 0 else []

        ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        archive_name = f"{collection_name}_{ts}.json"
        archive_path = str(Path(self.archive_dir) / archive_name)

        with open(archive_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str, ensure_ascii=False)

        logger.info(
            "Coleccion '%s' archivada: %s (%d registros)",
            collection_name,
            archive_path,
            len(data),
        )
        return archive_path

    # ------------------------------------------------------------------
    # Internal — migration core
    # ------------------------------------------------------------------

    def _migrate_collection(
        self,
        old_db: Any,
        target_store: Any,
        collection_name: str,
    ) -> int:
        """
        Migra UNA coleccion desde la BD vieja a la nueva.

        Lee todas las filas de la coleccion origen, transforma cada fila al
        schema actual y las reinserta usando LanceVectorStore.insert().

        Returns:
            Numero de registros migrados.
        """
        rows = _load_collection_rows(old_db, collection_name)
        if not rows:
            return 0

        vectors_list, metadata_list = self._build_vectors_and_metadata(rows)
        if not vectors_list:
            return 0

        vectors_list = _normalize_vector_dims(vectors_list, collection_name)
        vectors = np.stack(vectors_list)
        self._warn_dimension_mismatch(vectors, target_store, collection_name)

        ids = target_store.insert(collection_name, vectors, metadata_list)
        return len(ids)

    def _build_vectors_and_metadata(
        self, rows: list[dict[str, Any]]
    ) -> tuple[list[np.ndarray], list[dict[str, Any]]]:
        """Convierte filas legacy en vectores float32 y metadata.

        Args:
            rows: Filas leidas de la coleccion origen.

        Returns:
            (vectors_list, metadata_list) alineadas por fila.
        """
        vectors_list: list[np.ndarray] = []
        metadata_list: list[dict[str, Any]] = []
        for row in rows:
            vec_raw = row.get("vector")
            if vec_raw is not None:
                vec = np.array(vec_raw, dtype=np.float32).flatten()
            else:
                vec = np.zeros(384, dtype=np.float32)
            vectors_list.append(vec)
            metadata_list.append(self._reconstruct_metadata(row))
        return vectors_list, metadata_list

    def _warn_dimension_mismatch(
        self, vectors: np.ndarray, target_store: Any, collection_name: str
    ) -> None:
        """Registra una advertencia si la dimension no coincide con la esperada.

        Args:
            vectors: Matriz apilada de vectores.
            target_store: Store destino con ``_embedding_dim`` opcional.
            collection_name: Nombre de la coleccion migrada.
        """
        expected_dim = getattr(target_store, "_embedding_dim", 384)
        if vectors.shape[1] != expected_dim:
            logger.warning(
                "Coleccion '%s': vectores dim %d != esperada %d. Adaptando.",
                collection_name,
                vectors.shape[1],
                expected_dim,
            )

    @staticmethod
    def _reconstruct_metadata(row: dict[str, Any]) -> dict[str, Any]:
        """
        Reconstruye un dict de metadata desde una fila de LanceDB legacy.

        Toma el campo metadata (JSON string) como base y le incorpora
        los campos top-level que NO son columnas estandar de LanceDB.
        """
        meta_raw = row.get("metadata", "{}")
        if isinstance(meta_raw, str):
            try:
                meta: dict[str, Any] = json.loads(meta_raw)
            except (json.JSONDecodeError, TypeError):
                meta = {}
        elif isinstance(meta_raw, dict):
            meta = dict(meta_raw)
        else:
            meta = {}

        for key, val in row.items():
            if key in _STANDARD_COLS:
                continue
            if isinstance(val, str):
                try:
                    meta[key] = json.loads(val)
                except (json.JSONDecodeError, TypeError):
                    meta[key] = val
            else:
                meta[key] = val

        return meta


def _load_collection_rows(old_db: Any, collection_name: str) -> list[dict[str, Any]]:
    """Lee todas las filas de una coleccion legacy.

    Args:
        old_db: Conexion LanceDB origen.
        collection_name: Nombre de la coleccion.

    Returns:
        Lista de filas (vacia si la coleccion no tiene datos).
    """
    old_tbl = old_db.open_table(collection_name)
    row_count = old_tbl.count_rows()
    if row_count == 0:
        logger.info("Coleccion '%s' vacia -- sin datos que migrar.", collection_name)
        return []
    rows: list[dict[str, Any]] = old_tbl.head(row_count).to_pylist()
    if not rows:
        logger.info("Coleccion '%s' vacia - sin datos que migrar.", collection_name)
        return []
    return rows


def _normalize_vector_dims(
    vectors_list: list[np.ndarray], collection_name: str
) -> list[np.ndarray]:
    """Trunca/rellena vectores si la coleccion mezcla dimensiones.

    Args:
        vectors_list: Vectores de la coleccion.
        collection_name: Nombre de la coleccion (para logging).

    Returns:
        Lista de vectores homogeneos a la dimension maxima.
    """
    dims = {v.shape[0] for v in vectors_list}
    if len(dims) > 1:
        logger.warning(
            "Coleccion '%s': dimension de vectores variable %s. "
            "Se truncara/padeara a %d.",
            collection_name,
            dims,
            max(dims),
        )
        target_dim = max(dims)
        vectors_list = [adapt_vector(v, target_dim) for v in vectors_list]
    return vectors_list
