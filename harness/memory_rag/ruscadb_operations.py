"""Operaciones operacionales y DDL del C-ABI de RuscaDB.

Submodulo extraido de ``harness.memory_rag.ruscadb`` (SP-18, strangler):
agrupa indices, evolucion de esquema, integridad, backup, EXPLAIN,
time-travel, cifrado y contadores (LSN y filas afectadas). La fachada
publica sigue siendo ``harness.memory_rag.ruscadb``.
"""

from __future__ import annotations

import ctypes
import json as _json
import os
from ctypes import c_int, c_size_t, c_uint32, c_uint64, c_void_p
from typing import Any, cast

from .ruscadb_loading import _check, _lib, _require


def create_index(handle: c_void_p, table: str, column: str) -> None:
    """Crea un indice secundario sobre ``table.column``.

    Args:
        handle: Handle devuelto por :func:`open`.
        table: Tabla destino.
        column: Columna a indexar.

    Raises:
        RuscadbError: si la DLL no lo soporta o el motor falla.
    """
    _require("ruscadb_create_index")
    _check(_lib().ruscadb_create_index(handle, table.encode("utf-8"), column.encode("utf-8")))


def alter_table_add_column(
    handle: c_void_p, table: str, column: str, type_code: int = 2
) -> None:
    """Agrega una columna a una tabla existente (ALTER TABLE ADD COLUMN).

    Args:
        handle: Handle abierto.
        table: Tabla a evolucionar.
        column: Columna nueva.
        type_code: 0=INT, 1=FLOAT, 2=TEXT, 3=BOOL.

    Raises:
        RuscadbError: si la DLL no exporta ``ruscadb_alter_table`` o el motor
            rechaza la evolucion.
    """
    _require("ruscadb_alter_table")
    _check(
        _lib().ruscadb_alter_table(
            handle, table.encode("utf-8"), column.encode("utf-8"), c_int(type_code)
        )
    )


def last_affected() -> int:
    """Devuelve las filas afectadas por el ultimo update/delete.

    Returns:
        Numero de filas (0 si no hubo cambios).
    """
    library = _lib()
    if getattr(library, "ruscadb_last_affected", None) is None:
        return 0
    return int(library.ruscadb_last_affected())


def last_lsn(handle: c_void_p) -> int:
    """Devuelve el LSN del ultimo commit confirmado."""
    library = _lib()
    if getattr(library, "ruscadb_last_lsn", None) is None:
        return 0
    return int(library.ruscadb_last_lsn(handle))


def integrity_check(handle: c_void_p) -> dict[str, Any]:
    """Ejecuta la verificacion de integridad del motor.

    Args:
        handle: Handle abierto.

    Returns:
        Reporte con ``wal_ok``, ``heap_ok``, ``vector_ok`` y ``details``.
    """
    _require("ruscadb_integrity_check")
    buffer = ctypes.create_string_buffer(65536)
    _check(_lib().ruscadb_integrity_check(handle, buffer, c_size_t(len(buffer))))
    return cast(dict[str, Any], _json.loads(buffer.value.decode("utf-8", errors="replace")))


def backup(handle: c_void_p, destination: str | os.PathLike[str]) -> int:
    """Crea un backup online de la base en ``destination``.

    Args:
        handle: Handle abierto.
        destination: Ruta destino del backup.

    Returns:
        Numero de archivos copiados.
    """
    _require("ruscadb_backup")
    _check(_lib().ruscadb_backup(handle, os.fsencode(os.fspath(destination))))
    return last_affected()


def explain(handle: c_void_p, sql: str) -> list[str]:
    """Devuelve el plan de ejecucion de una consulta RQL.

    Args:
        handle: Handle abierto.
        sql: Consulta RQL.

    Returns:
        Lineas del plan.
    """
    _require("ruscadb_explain")
    # El motor espera la sentencia `EXPLAIN ...` completa.
    query = sql.strip()
    if not query.upper().startswith("EXPLAIN"):
        query = "EXPLAIN " + query
    buffer = ctypes.create_string_buffer(65536)
    _check(
        _lib().ruscadb_explain(
            handle, query.encode("utf-8"), buffer, c_size_t(len(buffer))
        )
    )
    return cast(list[str], _json.loads(buffer.value.decode("utf-8", errors="replace")))


def execute_at(handle: c_void_p, sql: str, snapshot_tx_id: int = 0) -> list[Any]:
    """Ejecuta una consulta en un snapshot historico (time travel, SPEC-0129).

    Args:
        handle: Handle abierto.
        sql: Consulta RQL.
        snapshot_tx_id: TxId (LSN) del snapshot; 0 = snapshot actual.

    Returns:
        Filas visibles en ese snapshot.
    """
    _require("ruscadb_execute_at")
    buffer = ctypes.create_string_buffer(65536)
    _check(
        _lib().ruscadb_execute_at(
            handle, sql.encode("utf-8"), c_uint64(snapshot_tx_id), buffer, c_size_t(len(buffer))
        )
    )
    return cast(list[Any], _json.loads(buffer.value.decode("utf-8", errors="replace")))


def open_encrypted(
    data_path: str | os.PathLike[str],
    passphrase: str,
    pool_capacity: int = 8,
) -> c_void_p:
    """Abre (o crea) una base cifrada con passphrase (Argon2id).

    Args:
        data_path: Ruta del archivo de paginas.
        passphrase: Secreto del usuario.
        pool_capacity: Numero de marcos del buffer pool.

    Returns:
        El handle opaco del ABI.
    """
    _require("ruscadb_open_encrypted")
    handle = c_void_p()
    _check(
        _lib().ruscadb_open_encrypted(
            os.fsencode(os.fspath(data_path)),
            c_uint32(pool_capacity),
            passphrase.encode("utf-8"),
            ctypes.byref(handle),
        )
    )
    return handle
