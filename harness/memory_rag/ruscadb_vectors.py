"""Cuantizacion RaBitQ y busquedas KNN sobre el C-ABI de RuscaDB.

Submodulo extraido de ``harness.memory_rag.ruscadb`` (SP-18, strangler):
agrupa ``quantize``, ``search_bq``, ``search_quantized`` y
``search_filtered`` con el reintento de buffers crecientes. La fachada
publica sigue siendo ``harness.memory_rag.ruscadb``.
"""

from __future__ import annotations

import ctypes
import json as _json
from collections.abc import Callable
from ctypes import c_size_t, c_void_p
from typing import Any, cast

from .ruscadb_loading import (
    RC_BUFFER_TOO_SMALL,
    RC_OK,
    RuscadbError,
    _check,
    _lib,
    _require,
)

#: Tamano de los buffers de salida que se prueban en las busquedas KNN.
_SEARCH_BUFFER_SIZES = (65536, 1 << 20, 1 << 22)


def quantize(vectors: Any, dim: int) -> tuple[bytes, list[float]]:
    """Cuantiza vectores f32 a codigos RaBitQ (1 bit por dimension).

    Args:
        vectors: Matriz ``(n, dim)`` o vector unico.
        dim: Dimension de los vectores.

    Returns:
        ``(codigos, normas)``: ``n * ceil(dim/8)`` bytes y ``n`` normas.

    Raises:
        RuscadbError: si la DLL no exporta ``ruscadb_quantize`` o el motor
            rechaza la entrada.
    """
    import numpy as np

    _require("ruscadb_quantize")
    array = np.asarray(vectors, dtype=np.float32)
    if array.ndim == 1:
        array = array.reshape(1, -1)
    return _run_quantize(array, int(dim))


def _run_quantize(array: Any, dim: int) -> tuple[bytes, list[float]]:
    """Reserva buffers, llama al ABI y devuelve ``(codigos, normas)``."""
    import numpy as np

    count = int(array.shape[0])
    code_len = (dim + 7) // 8
    codes = (ctypes.c_ubyte * max(count * code_len, 1))()
    norms = (ctypes.c_float * max(count, 1))()
    flat = np.ascontiguousarray(array.reshape(-1))
    _check(
        _lib().ruscadb_quantize(
            flat.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            c_size_t(count),
            c_size_t(dim),
            codes,
            c_size_t(count * code_len),
            norms,
            c_size_t(count),
        )
    )
    return bytes(codes[: count * code_len]), [float(value) for value in norms[:count]]


def _parse_bq_hits(text: str, json_module: Any) -> list[dict[str, object]]:
    """Parsea el JSON de hits y descarta elementos no-dict."""
    parsed = json_module.loads(text) if text else []
    return [hit for hit in parsed if isinstance(hit, dict)]


def _query_pointer(query: Any) -> tuple[Any, Any]:
    """Convierte ``query`` en vector f32 contiguo y devuelve ``(vector, puntero)``."""
    import numpy as np

    vector = np.ascontiguousarray(np.asarray(query, dtype=np.float32).reshape(-1))
    pointer = vector.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    return vector, pointer


def _search_with_buffers(call: Callable[[Any, int], int], empty_message: str) -> str:
    """Invoca una busqueda KNN reintentando con buffers crecientes.

    Args:
        call: Funcion que recibe ``(buffer, tamano)`` y devuelve el codigo ABI.
        empty_message: Mensaje si todos los buffers resultan insuficientes.

    Returns:
        El JSON de hits como texto UTF-8.

    Raises:
        RuscadbError: si el ABI devuelve un error distinto de buffer corto.
    """
    for size in _SEARCH_BUFFER_SIZES:
        buffer = ctypes.create_string_buffer(size)
        rc = call(buffer, size)
        if rc == RC_OK:
            return buffer.value.decode("utf-8", errors="replace")
        if rc != RC_BUFFER_TOO_SMALL:
            _check(rc)
    raise RuscadbError(RC_BUFFER_TOO_SMALL, empty_message)


def _search_bq_payload(
    handle: c_void_p,
    table: str,
    pointer: Any,
    dim: int,
    top_k: int,
    oversample: int,
) -> str:
    """Llama a ``ruscadb_search_bq`` reintentando con buffers mayores."""
    def call(buffer: Any, size: int) -> int:
        """Invoca el simbolo ABI con el buffer y tamano dados."""
        return cast(int, _lib().ruscadb_search_bq(
            handle,
            table.encode("utf-8"),
            pointer,
            c_size_t(dim),
            c_size_t(int(top_k)),
            c_size_t(max(int(oversample), 1)),
            buffer,
            c_size_t(size),
        ))

    return _search_with_buffers(
        call, "ruscadb_search_bq: buffer insuficiente incluso con 4 MiB"
    )


def search_bq(
    handle: c_void_p,
    table: str,
    query: Any,
    top_k: int = 10,
    oversample: int = 3,
) -> list[dict[str, object]]:
    """KNN binario RaBitQ con oversampling + rescore exacto float32.

    Args:
        handle: Handle abierto.
        table: Tabla con indice vectorial.
        query: Vector de consulta.
        top_k: Resultados deseados.
        oversample: Candidatos antes del rescore (>= 1).

    Returns:
        Lista de ``{"id": RecordId, "distance": float}`` ordenada por distancia.

    Raises:
        RuscadbError: si la DLL no exporta ``ruscadb_search_bq`` o el motor
            rechaza la consulta.
    """
    _require("ruscadb_search_bq")
    vector, pointer = _query_pointer(query)
    text = _search_bq_payload(
        handle, table, pointer, vector.size, top_k, oversample
    )
    return _parse_bq_hits(text, _json)


def search_quantized(
    handle: c_void_p, table: str, query: Any, top_k: int = 10
) -> list[dict[str, object]]:
    """KNN cuantizado RaBitQ + rerank; devuelve ``[{id, distance}]``."""
    _require("ruscadb_search_quantized")
    vector, pointer = _query_pointer(query)
    table_bytes = table.encode("utf-8")

    def call(buffer: Any, size: int) -> int:
        """Invoca el simbolo ABI con el buffer y tamano dados."""
        return cast(int, _lib().ruscadb_search_quantized(
            handle, table_bytes, pointer,
            c_size_t(vector.size), c_size_t(int(top_k)), buffer, c_size_t(size),
        ))

    text = _search_with_buffers(
        call, "ruscadb_search_quantized: buffer insuficiente"
    )
    return _parse_bq_hits(text, _json)


def search_filtered(
    handle: c_void_p, table: str, query: Any, allowed_ids: list[str], top_k: int = 10
) -> list[dict[str, object]]:
    """KNN filtrado ACORN restringido a ``RecordId``; devuelve hits."""
    _require("ruscadb_search_filtered")
    vector, pointer = _query_pointer(query)
    table_bytes = table.encode("utf-8")
    allowed = _json.dumps([str(item) for item in allowed_ids]).encode("utf-8")

    def call(buffer: Any, size: int) -> int:
        """Invoca el simbolo ABI con el buffer y tamano dados."""
        return cast(int, _lib().ruscadb_search_filtered(
            handle, table_bytes, pointer,
            c_size_t(vector.size), c_size_t(int(top_k)),
            allowed, buffer, c_size_t(size),
        ))

    text = _search_with_buffers(
        call, "ruscadb_search_filtered: buffer insuficiente"
    )
    return _parse_bq_hits(text, _json)
