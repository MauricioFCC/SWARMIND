"""Mixins de backend para ``LanceVectorStore``.

Extraido mecanicamente de ``lance_vector_store.py`` (regla AGR < 500 lineas).
Contiene los metodos privados de backend (LanceDB e in-memory) como mixins
para que ``LanceVectorStore`` (en ``core.py``) conserve la misma API publica
y privada sin cambios de logica ni de firmas.

Imports relativos: ``..`` apunta a ``harness.memory_rag`` (modulos hermanos).

Submodulo de memoria en ``backends_memory.py``; se re-exporta
``_MemoryBackendMixin`` para conservar imports historicos.
"""
from __future__ import annotations

import json
import logging
import re
import uuid
from datetime import UTC, datetime  # noqa: F401
from itertools import starmap
from typing import Any

import numpy as np

from ..lance_migration import generate_sample_row, serialize_for_schema
from ..lance_schemas import DEFAULT_COLLECTIONS
from .backends_memory import _MemoryBackendMixin
from .exceptions import CollectionNotFoundError, VectorStoreError
from .models import _Collection, _StoredItem  # noqa: F401

__all__ = ["_LanceDBBackendMixin", "_MemoryBackendMixin"]

logger = logging.getLogger("harness.memory_rag.lance_vector_store")

# Allowlist de nombres de campo para clausulas WHERE (CWE-943).
_FILTER_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_]{1,64}$")
# Caracteres prohibidos en valores string: cierran/escapan el literal SQL.
_UNSAFE_FILTER_CHARS = ("'", '"', "\\")


def _invalid_filter_key_message(key: Any) -> str:
    """Mensaje accionable para una clave de filtro rechazada.

    Args:
        key: Clave rechazada.

    Returns:
        Mensaje WHAT/WHY/WHERE/EXPECTED.
    """
    return (
        "Filtro LanceDB invalido (key); "
        f"WHAT=clave rechazada {key!r}; "
        "WHY=previene inyeccion de filtros (CWE-943); "
        "WHERE=_update_records_lancedb; "
        "EXPECTED=^[A-Za-z0-9_]{1,64}$"
    )


def _invalid_filter_string_message(value: str) -> str:
    """Mensaje accionable para un string de filtro rechazado.

    Args:
        value: Valor string rechazado.

    Returns:
        Mensaje WHAT/WHY/WHERE/EXPECTED.
    """
    return (
        "Filtro LanceDB invalido (value); "
        f"WHAT=string rechazado {value!r}; "
        "WHY=previene inyeccion de filtros (CWE-943); "
        "WHERE=_update_records_lancedb; "
        "EXPECTED=sin ' \" \\\\"
    )


def _invalid_filter_type_message(value: Any) -> str:
    """Mensaje accionable para un tipo de filtro no soportado.

    Args:
        value: Valor de tipo rechazado.

    Returns:
        Mensaje WHAT/WHY/WHERE.
    """
    return (
        "Filtro LanceDB invalido (value); "
        f"WHAT=tipo no soportado {type(value).__name__}; "
        "WHY=solo se permiten str/int/float/bool/None; "
        "WHERE=_update_records_lancedb"
    )


def _decode_result_metadata(results: list[dict[str, Any]]) -> None:
    """Convierte metadata JSON string a dict in-place en cada resultado.

    Args:
        results: Resultados crudos de LanceDB.
    """
    for r in results:
        m = r.get("metadata", r)
        if isinstance(m, str):
            try:
                r["metadata"] = json.loads(m)
            except (json.JSONDecodeError, TypeError):
                r["metadata"] = {}


def _filter_search_results(
    results: list[dict[str, Any]], filters: dict[str, Any],
) -> list[dict[str, Any]]:
    """Filtra resultados por campos top-level o de metadata.

    Args:
        results: Resultados con metadata ya decodificada.
        filters: Filtros ``campo=valor`` a satisfacer.

    Returns:
        Resultados que cumplen todos los filtros.
    """
    return [
        r
        for r in results
        if all(
            r.get(k) == v or r.get("metadata", {}).get(k) == v
            for k, v in filters.items()
        )
    ]


def _search_result_row(record: dict[str, Any]) -> dict[str, Any]:
    """Normaliza un resultado de LanceDB al formato publico.

    Args:
        record: Registro crudo de LanceDB.

    Returns:
        Dict con id, score, metadata y created_at.
    """
    return {
        "id": record.get("id", ""),
        "score": record.get("_distance", record.get("score", 0.0)),
        "metadata": record.get("metadata", {}),
        "created_at": record.get("created_at", ""),
    }


class _LanceDBBackendMixin:
    """Metodos privados de backend LanceDB para ``LanceVectorStore``."""

    _db: Any
    _lancedb_available: bool

    @staticmethod
    def _try_import_lancedb() -> Any:
        """Safely attempt to import lancedb; return None on failure."""
        try:
            import lancedb
            return lancedb
        except ImportError as exc:
            logger.debug(
                "lance_backend: WHAT=lancedb no disponible; WHY=%s; "
                "WHERE=_try_import_lancedb",
                exc,
            )
            return None

    def _ensure_lancedb_collections(self) -> None:
        """Create default tables in LanceDB if they don't exist.

        LanceDB 0.33+ requires schema to be defined at creation time.
        Uses generate_sample_row() from lance_migration.py (que a su vez
        usa _infer_schema_recursive() para inferencia recursiva de tipos).
        """
        if not self._lancedb_available or self._db is None:
            return
        existing = set(self._db.list_tables().tables)
        for name in DEFAULT_COLLECTIONS:
            if name in existing:
                continue
            sample = generate_sample_row(name)
            try:
                self._db.create_table(name, data=[sample], mode="create")
                tbl = self._db.open_table(name)
                tbl.delete("id = 'init'")
                logger.info("Created LanceDB table '%s' with full schema", name)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Could not create table '%s': %s", name, exc)

    def _insert_lancedb(
        self,
        collection: str,
        vectors: np.ndarray,
        metadata: list[dict[str, Any]],
        now: str,
    ) -> list[str]:
        """Inserta vectores en una tabla LanceDB (helper de ``insert``)."""
        tbl = self._db.open_table(collection)
        field_names = {field.name for field in tbl.schema}
        self._check_vector_dim(tbl, collection, int(vectors.shape[1]))
        ids: list[str] = []
        rows: list[dict[str, Any]] = []
        for i in range(vectors.shape[0]):
            rid = str(uuid.uuid4())
            ids.append(rid)
            rows.append(self._lancedb_row(rid, vectors[i], metadata[i], now, field_names))
        tbl.add(rows)
        return ids

    @staticmethod
    def _check_vector_dim(tbl: Any, collection: str, dim: int) -> None:
        """Falla con mensaje accionable si el embedding no encaja en la tabla."""
        try:
            vector_type = tbl.schema.field("vector").type
        except (AttributeError, KeyError, TypeError) as exc:
            logger.debug(
                "lance_backend: WHAT=no se pudo inferir tipo de vector; WHY=%s; "
                "WHERE=_check_vector_dim; collection=%s",
                exc,
                collection,
            )
            return
        expected = getattr(vector_type, "list_size", None)
        if expected and int(expected) != int(dim):
            raise VectorStoreError(
                f"Dimension {dim} != {expected} de la tabla '{collection}'. "
                "Usa el mismo modelo de embedding o crea la coleccion con "
                "create_collection(name, dim=...)."
            )

    @staticmethod
    def _lancedb_row(
        rid: str,
        vector: np.ndarray,
        meta: dict[str, Any],
        now: str,
        field_names: set[str],
    ) -> dict[str, Any]:
        """Construye una fila valida para el schema LanceDB de la tabla."""
        row: dict[str, Any] = {
            "id": rid,
            "vector": vector.tolist(),
            "metadata": json.dumps(meta),
            "created_at": now,
        }
        for key, value in meta.items():
            # Solo columnas declaradas: el resto vive serializado en `metadata`
            # (LanceDB rechaza campos fuera del schema).
            if key != "metadata" and key in field_names:
                row[key] = serialize_for_schema(value)
        return row

    @staticmethod
    def _is_safe_filter_value(value: Any) -> bool:
        """Indica si un valor de filtro es seguro para interpolar en SQL.

        WHAT: comprueba que ``value`` sea escalar y que, si es string, no
        contenga comillas ni backslash.
        WHY: evita inyeccion de predicados en los filtros de LanceDB (CWE-943).
        WHERE: ``_LanceDBBackendMixin._update_records_lancedb``.

        Args:
            value: Valor de filtro a inspeccionar.

        Returns:
            True si el valor puede interpolarse sin riesgo.
        """
        if isinstance(value, str):
            return not any(ch in value for ch in _UNSAFE_FILTER_CHARS)
        return isinstance(value, (bool, int, float)) or value is None

    @classmethod
    def _safe_where_comparison(cls, key: Any, value: Any) -> str:
        """Construye una comparacion ``clave = valor`` segura para LanceDB.

        WHAT: valida ``key`` contra una allowlist y rechaza valores string
        con comillas o backslash antes de interpolarlos en una clausula WHERE.
        WHY: sin validacion, un filtro como ``{"x": "a' OR '1'='1"}`` inyecta
        predicados y altera el conjunto de registros afectados (CWE-943).
        WHERE: ``_LanceDBBackendMixin._update_records_lancedb``.

        Args:
            key: Nombre de campo; debe cumplir ``^[A-Za-z0-9_]{1,64}$``.
            value: Valor escalar; los strings deben carecer de ``'``/``"``/``\\``.

        Returns:
            Fragmento de comparacion listo para unir con ``AND``.

        Raises:
            ValueError: Si la clave o el valor no son seguros.
        """
        if not isinstance(key, str) or not _FILTER_KEY_PATTERN.match(key):
            raise ValueError(_invalid_filter_key_message(key))
        if isinstance(value, str):
            if not cls._is_safe_filter_value(value):
                raise ValueError(_invalid_filter_string_message(value))
            return f"{key} = '{value}'"
        if not cls._is_safe_filter_value(value):
            raise ValueError(_invalid_filter_type_message(value))
        return f"{key} = {value}"

    def _update_records_lancedb(
        self,
        collection: str,
        filters: dict[str, Any],
        updates: dict[str, Any],
    ) -> int:
        """Actualiza registros en LanceDB (helper de ``update_records``).

        Estratégia read-then-update: filtra con WHERE seguro, refresca el
        metadata JSON de cada registro (top-level + payload) saltando ids no
        seguros. Complejidad: O(k) updates para k resultados del filtro.
        """
        tbl = self._open_update_table(collection)
        where_clause = " AND ".join(
            list(starmap(self._safe_where_comparison, filters.items()))
        )
        existing = self._read_existing_records(tbl, where_clause)
        for record in existing:
            record_id = self._validated_record_id(record, collection)
            if record_id is None:
                continue
            self._update_single_record(tbl, record, record_id, updates, collection)
        return len(existing)

    def _open_update_table(self, collection: str) -> Any:
        """Abre la tabla de destino o llena ``CollectionNotFoundError``."""
        try:
            return self._db.open_table(collection)
        except Exception as exc:
            raise CollectionNotFoundError(
                f"Collection '{collection}' not found in LanceDB: {exc}"
            ) from exc

    def _read_existing_records(
        self, tbl: Any, where_clause: str
    ) -> list[dict[str, Any]]:
        """Lee los registros que cumplen el WHERE (lista vacía si falla)."""
        try:
            records = tbl.search().where(where_clause).to_list()
        except Exception as exc:  # noqa: BLE001 - degradar a 0 updates
            logger.warning(
                "_read_existing_records: fallo WHERE (%s); degrada a lista vacía", exc
            )
            return []
        return records if isinstance(records, list) else []

    def _validated_record_id(self, record: dict[str, Any], collection: str) -> str | None:
        """Id validado del registro (anti-inyección CWE-943) o ``None``."""
        record_id = record.get("id")
        if record_id and self._is_safe_filter_value(record_id):
            return str(record_id)
        if record_id:
            logger.warning(
                "update_records LanceDB: id no seguro omitido en '%s' "
                "(WHAT=id con comillas/backslash WHY=anti-inyección "
                "WHERE=_update_records_lancedb)",
                collection,
            )
        return None

    def _merged_meta(self, record: dict[str, Any], updates: dict[str, Any]) -> str:
        """Metadata JSON fusionada con los updates (casos str/dict/otro)."""
        meta_raw = record.get("metadata", "{}")
        if isinstance(meta_raw, dict):
            meta = meta_raw
        elif isinstance(meta_raw, str):
            try:
                meta = json.loads(meta_raw)
            except (json.JSONDecodeError, TypeError):
                meta = {}
        else:
            meta = {}
        meta.update(updates)
        return json.dumps(meta)

    def _update_single_record(
        self,
        tbl: Any,
        record: dict[str, Any],
        record_id: str,
        updates: dict[str, Any],
        collection: str,
    ) -> None:
        """Refresca top-level + metadata JSON de UN registro (fail-soft)."""
        update_values = {"metadata": self._merged_meta(record, updates), **updates}
        # Limpiar solo 'vector' del top-level (metadata debe actualizarse)
        update_values.pop("vector", None)
        try:
            tbl.update(where=f"id = '{record_id}'", values=update_values)
        except Exception as exc:  # noqa: BLE001 - un registro no detiene el lote
            logger.warning(
                "Failed to update record %s in '%s': %s",
                record_id, collection, exc,
            )

    def _open_search_table(self, collection: str) -> Any:
        """Abre la tabla de busqueda o lanza ``CollectionNotFoundError``.

        Args:
            collection: Nombre de la coleccion.

        Returns:
            Tabla LanceDB abierta.

        Raises:
            CollectionNotFoundError: Si la coleccion no existe.
        """
        try:
            return self._db.open_table(collection)
        except Exception as exc:
            raise CollectionNotFoundError(
                f"Collection '{collection}' not found in LanceDB: {exc}"
            ) from exc

    def _search_lancedb(
        self,
        collection: str,
        query_vector: np.ndarray,
        top_k: int,
        filters: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        """Busqueda por similitud en LanceDB (helper de ``search``)."""
        tbl = self._open_search_table(collection)
        query_list = query_vector.tolist()
        results = tbl.search(query_list).limit(top_k).to_list()
        _decode_result_metadata(results)
        if filters:
            results = _filter_search_results(results, filters)[:top_k]
        return [_search_result_row(r) for r in results]

    def _stats_lancedb(self, name: str) -> dict[str, Any]:
        """Estadisticas de una tabla LanceDB (helper de ``get_collection_stats``)."""
        try:
            tbl = self._db.open_table(name)
        except Exception as exc:
            raise CollectionNotFoundError(
                f"Collection '{name}' not found: {exc}"
            ) from exc
        # Usar count_rows() para item_count y to_arrow() para datos
        item_count = tbl.count_rows()
        schema = DEFAULT_COLLECTIONS.get(name, {}).get("schema", {})
        last_up = ""
        if item_count > 0:
            try:
                # Obtener solo la ultima fila para timestamp
                arrow_table = tbl.to_arrow()
                if arrow_table.num_rows > 0:
                    last_row = arrow_table.slice(arrow_table.num_rows - 1, 1)
                    if "created_at" in arrow_table.column_names:
                        last_up = str(last_row.column("created_at")[0].as_py())
            except Exception:  # noqa: BLE001
                last_up = ""
        return {
            "name": name,
            "item_count": item_count,
            "schema": schema,
            "last_updated": last_up,
        }
