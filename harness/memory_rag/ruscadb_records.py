# mypy: ignore-errors
"""CRUD MVCC y blob store sobre el C-ABI de RuscaDB.

Submodulo extraido de ``harness.memory_rag.ruscadb`` (SP-18, strangler):
agrupa ``update_record``, ``delete_record``, ``get_record`` y las
operaciones de blobs content-addressed. La fachada publica sigue siendo
``harness.memory_rag.ruscadb``.
"""

from __future__ import annotations

import ctypes
import json as _json
from ctypes import c_size_t, c_void_p
from typing import Any

from .ruscadb_loading import (
    _U8P,
    RC_BUFFER_TOO_SMALL,
    RuscadbError,
    _check,
    _lib,
    _require,
    last_error,
)
from .ruscadb_operations import last_affected


def update_record(handle: c_void_p, table: str, rid: str, scalars: dict[str, Any]) -> int:
    """Actualiza columnas de una fila por su ``RecordId`` (ULID).

    Args:
        handle: Handle devuelto por :func:`open`.
        table: Tabla destino.
        rid: ULID del registro.
        scalars: Columnas nuevas (parciales).

    Returns:
        1 si actualizo, 0 si la fila no existia.

    Raises:
        RuscadbError: si la DLL no lo soporta o el motor falla.
    """
    _require("ruscadb_update_record")
    payload = _json.dumps(scalars, ensure_ascii=False).encode("utf-8")
    _check(
        _lib().ruscadb_update_record(
            handle, table.encode("utf-8"), rid.encode("utf-8"), payload
        )
    )
    return last_affected()


def delete_record(handle: c_void_p, table: str, rid: str) -> int:
    """Borra logicamente (MVCC) una fila por su ``RecordId``.

    Args:
        handle: Handle devuelto por :func:`open`.
        table: Tabla destino.
        rid: ULID del registro.

    Returns:
        1 si borro, 0 si no existia.

    Raises:
        RuscadbError: si la DLL no lo soporta o el motor falla.
    """
    _require("ruscadb_delete_record")
    _check(
        _lib().ruscadb_delete_record(
            handle, table.encode("utf-8"), rid.encode("utf-8")
        )
    )
    return last_affected()


def _try_get_record(handle: c_void_p, table: str, rid: str, size: int) -> str | None:
    """Intenta leer un registro con un buffer de ``size`` bytes.

    Args:
        handle: Handle abierto.
        table: Tabla destino.
        rid: ULID del registro.
        size: Capacidad del buffer de salida.

    Returns:
        El JSON como texto, o None si el buffer fue insuficiente.
    """
    buffer = ctypes.create_string_buffer(size)
    code = int(
        _lib().ruscadb_get_record(
            handle, table.encode("utf-8"), rid.encode("utf-8"), buffer, c_size_t(size)
        )
    )
    if code == RC_BUFFER_TOO_SMALL:
        return None
    _check(code)
    return buffer.value.decode("utf-8", errors="replace")


def get_record(handle: c_void_p, table: str, rid: str) -> dict[str, Any] | None:
    """Devuelve el registro completo (escalares, doc, aristas, vector).

    Args:
        handle: Handle devuelto por :func:`open`.
        table: Tabla destino.
        rid: ULID del registro.

    Returns:
        El registro como dict, o None si no existe.

    Raises:
        RuscadbError: si la DLL no lo soporta o el motor falla.
    """
    _require("ruscadb_get_record")
    size = 65536
    for _ in range(8):
        text = _try_get_record(handle, table, rid, size)
        if text is None:
            size *= 4
            continue
        return _json.loads(text) if text else None
    raise RuscadbError(RC_BUFFER_TOO_SMALL, last_error())


def put_blob(handle: c_void_p, data: bytes) -> str:
    """Almacena un blob content-addressed y devuelve su hash SHA-256.

    Args:
        handle: Handle abierto con ``blob_path``.
        data: Contenido binario.

    Returns:
        El hash hexadecimal del blob.

    Raises:
        RuscadbError: si la DLL no lo soporta o el motor falla.
    """
    _require("ruscadb_put_blob")
    payload = bytes(data)
    buffer = (ctypes.c_uint8 * len(payload)).from_buffer_copy(payload)
    out = ctypes.create_string_buffer(128)
    _check(
        _lib().ruscadb_put_blob(
            handle, ctypes.cast(buffer, _U8P), c_size_t(len(payload)), out, c_size_t(len(out))
        )
    )
    return out.value.decode("utf-8", errors="replace")


def blob_len(handle: c_void_p, blob_hash: str) -> int:
    """Devuelve la longitud en bytes de un blob.

    Args:
        handle: Handle abierto con ``blob_path``.
        blob_hash: Hash devuelto por :func:`put_blob`.

    Returns:
        Longitud en bytes (0 si no existe).
    """
    library = _lib()
    if getattr(library, "ruscadb_blob_len", None) is None:
        return 0
    return int(library.ruscadb_blob_len(handle, blob_hash.encode("utf-8")))


def get_blob(handle: c_void_p, blob_hash: str) -> bytes:
    """Lee el contenido binario de un blob.

    Args:
        handle: Handle abierto con ``blob_path``.
        blob_hash: Hash devuelto por :func:`put_blob`.

    Returns:
        Los bytes del blob (vacio si no existe).

    Raises:
        RuscadbError: si la DLL no lo soporta o la lectura falla.
    """
    _require("ruscadb_get_blob")
    size = blob_len(handle, blob_hash)
    if size <= 0:
        return b""
    buffer = (ctypes.c_uint8 * size)()
    _check(
        _lib().ruscadb_get_blob(
            handle, blob_hash.encode("utf-8"), ctypes.cast(buffer, _U8P), c_size_t(size)
        )
    )
    return bytes(buffer)


def gc_blobs(handle: c_void_p) -> int:
    """Purga blobs sin referencias vivas.

    Args:
        handle: Handle abierto con ``blob_path``.

    Returns:
        Numero de blobs eliminados.
    """
    _require("ruscadb_gc_blobs")
    _check(_lib().ruscadb_gc_blobs(handle))
    return last_affected()
