"""Operaciones base del C-ABI de RuscaDB: apertura, paginas y RQL.

Submodulo extraido de ``harness.memory_rag.ruscadb`` (SP-18, strangler):
conserva la logica de reintento de apertura ante bloqueo transitorio,
lectura/escritura de paginas, ejecucion RQL y tablas basicas. La fachada
publica sigue siendo ``harness.memory_rag.ruscadb``.
"""

from __future__ import annotations

import ctypes
import json as _json
import os
from collections.abc import Callable
from ctypes import c_int, c_size_t, c_uint32, c_uint64, c_void_p
from typing import Any, cast

from .ruscadb_loading import (
    _U8P,
    PAGE_SIZE,
    RC_DOMAIN_ERROR,
    RuscadbError,
    _check,
    _lib,
    last_error,
)


def _is_transient_lock(exc: RuscadbError) -> bool:
    """Indica si el error corresponde a un bloqueo transitorio reintentable.

    Args:
        exc: Error devuelto por el ABI al abrir.

    Returns:
        True si el mensaje sugiere base en uso o bloqueada.
    """
    text = str(exc)
    return "base en uso" in text or "bloqueada" in text


def _retry_while_locked(
    operation: Callable[[], c_void_p], fallback_message: str
) -> c_void_p:
    """Ejecuta ``operation`` reintentando hasta 5 veces ante bloqueo.

    Args:
        operation: Apertura unica a reintentar.
        fallback_message: Mensaje si se agotan los intentos sin excepcion.

    Returns:
        El handle opaco devuelto por ``operation``.
    """
    import gc
    import time

    last_exc: RuscadbError | None = None
    for attempt in range(5):
        try:
            return operation()
        except RuscadbError as exc:
            last_exc = exc
            if not _is_transient_lock(exc):
                raise
            gc.collect()
            time.sleep(0.05 * (attempt + 1))
    if last_exc is not None:
        raise last_exc
    raise RuscadbError(RC_DOMAIN_ERROR, fallback_message)


def _open_once(data_path: str | os.PathLike[str], pool_capacity: int) -> c_void_p:
    """Apertura unica sin reintentos (implementacion de :func:`open`).

    Args:
        data_path: Ruta del archivo de paginas.
        pool_capacity: Numero de marcos del buffer pool.

    Returns:
        El handle opaco del ABI.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    handle = c_void_p()
    bytes_path = os.fsencode(os.fspath(data_path))
    _check(
        _lib().ruscadb_open(bytes_path, c_uint32(pool_capacity), ctypes.byref(handle))
    )
    return handle


def open(
    data_path: str | os.PathLike[str], pool_capacity: int = 8
) -> c_void_p:
    """Abre (o crea) una base RuscaDB.

    Reintenta unas pocas veces ante ``base en uso`` (lock transitorio por
    handles no liberados por el GC) ejecutando ``gc.collect()`` entre intentos.

    Args:
        data_path: Ruta del archivo de paginas.
        pool_capacity: Numero de marcos del buffer pool (>= 1).

    Returns:
        El handle opaco devuelto por el ABI.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    return _retry_while_locked(
        lambda: _open_once(data_path, pool_capacity), "open fallo sin detalle"
    )


def read_page(handle: c_void_p, page_id: int) -> bytes:
    """Lee una pagina completa (``PAGE_SIZE`` bytes).

    Args:
        handle: Handle devuelto por :func:`open`.
        page_id: Identificador de la pagina.

    Returns:
        El contenido de la pagina como ``bytes``.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    buffer = (ctypes.c_uint8 * PAGE_SIZE)()
    _check(
        _lib().ruscadb_read_page(
            handle, c_uint64(page_id), ctypes.cast(buffer, _U8P), c_size_t(PAGE_SIZE)
        )
    )
    return bytes(buffer)


def write_page(handle: c_void_p, page_id: int, data: bytes) -> None:
    """Escribe una pagina completa (``PAGE_SIZE`` bytes).

    Args:
        handle: Handle devuelto por :func:`open`.
        page_id: Identificador de la pagina.
        data: Contenido de exactamente ``PAGE_SIZE`` bytes.

    Raises:
        ValueError: si ``data`` no mide ``PAGE_SIZE`` bytes.
        RuscadbError: si el ABI devuelve un error.
    """
    payload = bytes(data)
    if len(payload) != PAGE_SIZE:
        raise ValueError(f"data debe medir PAGE_SIZE={PAGE_SIZE} bytes, no {len(payload)}")
    buffer = (ctypes.c_uint8 * PAGE_SIZE).from_buffer_copy(payload)
    _check(
        _lib().ruscadb_write_page(
            handle, c_uint64(page_id), ctypes.cast(buffer, _U8P), c_size_t(PAGE_SIZE)
        )
    )


def commit(handle: c_void_p) -> None:
    """Confirma los cambios pendientes (WAL-first + fsync).

    Args:
        handle: Handle devuelto por :func:`open`.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    _check(_lib().ruscadb_commit(handle))


def close(handle: c_void_p) -> None:
    """Cierra el handle y libera el motor.

    Args:
        handle: Handle devuelto por :func:`open`.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    _check(_lib().ruscadb_close(handle))


def execute(handle: c_void_p, sql: str) -> str:
    """Ejecuta una consulta RQL y devuelve el JSON de las filas.

    Esquema JSON: array de filas; cada fila es un objeto ``columna -> valor``
    y cada valor usa la forma externa de ``ScalarValue`` (por ejemplo
    ``{"Int": 1}`` o ``{"Text": "x"}``).

    Args:
        handle: Handle devuelto por :func:`open`.
        sql: Consulta RQL en texto UTF-8.

    Returns:
        El JSON serializado de las filas.

    Raises:
        RuscadbError: si la consulta o el handle fallan.
    """
    library = _lib()
    encoded = sql.encode("utf-8")
    length = int(library.ruscadb_execute_len(handle, encoded))
    if length <= 0:
        raise RuscadbError(RC_DOMAIN_ERROR, last_error())
    buffer = ctypes.create_string_buffer(length + 1)
    _check(library.ruscadb_execute(handle, encoded, buffer, c_size_t(len(buffer))))
    return buffer.value.decode("utf-8", errors="replace")


def create_table(handle: c_void_p, name: str, columns: Any) -> None:
    """Crea una tabla con el esquema JSON ``columns``.

    Args:
        handle: Handle abierto.
        name: Nombre de la tabla.
        columns: Columnas del esquema serializables a JSON.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    payload = _json.dumps(columns, ensure_ascii=False).encode('utf-8')
    name_b = name.encode('utf-8')
    _check(_lib().ruscadb_create_table(handle, name_b, ctypes.c_char_p(payload + b'\x00')))


def insert_record(handle: c_void_p, table: str, record: Any) -> None:
    """Inserta un registro JSON en ``table``.

    Args:
        handle: Handle abierto.
        table: Tabla destino.
        record: Registro serializable a JSON.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    payload = _json.dumps(record, ensure_ascii=False).encode('utf-8')
    table_b = table.encode('utf-8')
    _check(_lib().ruscadb_insert_record(handle, table_b, ctypes.c_char_p(payload + b'\x00')))


def list_tables(handle: c_void_p) -> list[str]:
    """Lista los nombres de tablas de la base.

    Args:
        handle: Handle abierto.

    Returns:
        Lista de nombres de tabla.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    buf_size = 65536
    buf = ctypes.create_string_buffer(buf_size)
    rc = _lib().ruscadb_list_tables(handle, buf, c_size_t(buf_size))
    _check(rc)
    text = buf.value.decode('utf-8', errors='replace')
    try:
        return cast(list[str], _json.loads(text))
    except _json.JSONDecodeError:
        return [t for t in text.split(',') if t]


def last_inserted_id() -> str:
    """Devuelve el ULID del ultimo registro insertado en este hilo."""
    buf_size = 64
    buf = ctypes.create_string_buffer(buf_size)
    length = int(_lib().ruscadb_last_inserted_id(buf, c_size_t(buf_size)))
    if length <= 0:
        return ''
    return buf.value.decode('utf-8', errors='replace')


def _open_opts_once(
    library: Any,
    data_path: str | os.PathLike[str],
    pool_capacity: int,
    blob_path: str | os.PathLike[str] | None,
    readonly: bool,
) -> c_void_p:
    """Apertura unica con opciones extendidas (sin reintentos)."""
    handle = c_void_p()
    bytes_path = os.fsencode(os.fspath(data_path))
    blob_bytes = os.fsencode(os.fspath(blob_path)) if blob_path else None
    _check(
        library.ruscadb_open_opts(
            bytes_path,
            c_uint32(pool_capacity),
            blob_bytes,
            c_int(1 if readonly else 0),
            ctypes.byref(handle),
        )
    )
    return handle


def open_with_options(
    data_path: str | os.PathLike[str],
    pool_capacity: int = 8,
    blob_path: str | os.PathLike[str] | None = None,
    readonly: bool = False,
) -> c_void_p:
    """Abre una base con blob store opcional y modo solo lectura.

    Args:
        data_path: Ruta del archivo de paginas.
        pool_capacity: Numero de marcos del buffer pool.
        blob_path: Directorio del blob store, o None.
        readonly: Abre en modo solo lectura (lectores concurrentes).

    Returns:
        El handle opaco del ABI.

    Raises:
        RuscadbError: si el ABI devuelve un error.
    """
    library = _lib()
    if getattr(library, "ruscadb_open_opts", None) is None:
        return open(data_path, pool_capacity)
    return _retry_while_locked(
        lambda: _open_opts_once(library, data_path, pool_capacity, blob_path, readonly),
        "open_with_options fallo sin detalle",
    )
