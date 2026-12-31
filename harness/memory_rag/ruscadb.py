"""Fachada publica del wrapper Python (ctypes) sobre el C-ABI de RuscaDB.

Carga la biblioteca dinamica `ruscadb_ffi` compilada con
``cargo build -p ruscadb-ffi`` y expone una API delgada: ``open``,
``read_page``, ``write_page``, ``commit``, ``close``, ``execute`` y
``last_error``. No reimplementa logica: todo el trabajo lo hace el motor Rust
a traves del ABI.

Implementacion dividida en submodulos (SP-18, strangler) para respetar el
limite de tamano; esta fachada re-exporta todos los simbolos historicos para
que ``from harness.memory_rag.ruscadb import X`` siga funcionando identico:

- :mod:`.ruscadb_loading`: carga de DLL, errores y capacidades.
- :mod:`.ruscadb_core`: apertura, paginas y RQL basico.
- :mod:`.ruscadb_operations`: DDL, integridad, backup, EXPLAIN y time-travel.
- :mod:`.ruscadb_records`: CRUD MVCC y blob store.
- :mod:`.ruscadb_vectors`: cuantizacion RaBitQ y busquedas KNN.

Uso:
    import ruscadb

    handle = ruscadb.open("mi.db", pool_capacity=8)
    ruscadb.write_page(handle, 0, bytes(ruscadb.PAGE_SIZE))
    ruscadb.commit(handle)
    ruscadb.close(handle)

La ruta de la biblioteca se toma de ``RUSCADB_FFI_LIB`` o de
``target/{debug,release}`` (ver :func:`load_library`).
"""

from __future__ import annotations

from .ruscadb_core import (
    _open_once,  # noqa: F401
    close,
    commit,
    create_table,
    execute,
    insert_record,
    last_inserted_id,
    list_tables,
    open,
    open_with_options,
    read_page,
    write_page,
)
from .ruscadb_loading import (  # noqa: F401
    _CAPABILITY_NAMES,
    _HANDLE_P,
    _LIB,
    _U8P,
    PAGE_SIZE,
    RC_BUFFER_TOO_SMALL,
    RC_DOMAIN_ERROR,
    RC_INVALID_HANDLE,
    RC_NULL_POINTER,
    RC_OK,
    RC_PANIC,
    RuscadbError,
    _bind_extended,
    _bind_optional,
    _check,
    _lib,
    _library_candidates,
    _library_names,
    _locate_library,
    _require,
    capabilities,
    last_error,
    load_library,
)
from .ruscadb_operations import (
    alter_table_add_column,  # noqa: F401
    backup,
    create_index,
    execute_at,
    explain,
    integrity_check,
    last_affected,
    last_lsn,
    open_encrypted,
)
from .ruscadb_records import (
    blob_len,
    delete_record,
    gc_blobs,
    get_blob,
    get_record,
    put_blob,
    update_record,
)
from .ruscadb_vectors import (
    _parse_bq_hits,  # noqa: F401
    _run_quantize,  # noqa: F401
    _search_bq_payload,  # noqa: F401
    search_bq,
    search_filtered,
    search_quantized,
)
from .ruscadb_vectors import quantize as _quantize

quantize = _quantize

__all__ = [
    "PAGE_SIZE",
    "RC_BUFFER_TOO_SMALL",
    "RC_DOMAIN_ERROR",
    "RC_INVALID_HANDLE",
    "RC_NULL_POINTER",
    "RC_OK",
    "RC_PANIC",
    "RuscadbError",
    "backup",
    "blob_len",
    "capabilities",
    "close",
    "commit",
    "create_index",
    "create_table",
    "delete_record",
    "execute",
    "execute_at",
    "explain",
    "gc_blobs",
    "get_blob",
    "get_record",
    "insert_record",
    "integrity_check",
    "last_affected",
    "last_error",
    "last_inserted_id",
    "last_lsn",
    "list_tables",
    "load_library",
    "open",
    "open_encrypted",
    "open_with_options",
    "put_blob",
    "read_page",
    "search_bq",
    "search_filtered",
    "search_quantized",
    "update_record",
    "write_page",
]
