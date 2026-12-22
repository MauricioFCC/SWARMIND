# mypy: ignore-errors
"""Carga del C-ABI de RuscaDB, errores y deteccion de capacidades.

Submodulo extraido de ``harness.memory_rag.ruscadb`` (SP-18, strangler):
conserva el comportamiento exacto del cargador de la biblioteca dinamica
``ruscadb_ffi``, la conversion de codigos de retorno en
:class:`RuscadbError` y el informe :func:`capabilities`. La fachada publica
sigue siendo ``harness.memory_rag.ruscadb``.
"""

from __future__ import annotations

import ctypes
import os
import sys
from ctypes import POINTER, c_char_p, c_int, c_size_t, c_uint32, c_uint64, c_void_p
from pathlib import Path
from typing import Any

#: Tamano de pagina de RuscaDB (4 KiB), espejo del C-ABI.
PAGE_SIZE = 4096

#: Codigos de retorno del C-ABI.
RC_OK = 0
RC_NULL_POINTER = 1
RC_INVALID_HANDLE = 2
RC_DOMAIN_ERROR = 3
RC_PANIC = 4
RC_BUFFER_TOO_SMALL = 5

_U8P = POINTER(ctypes.c_uint8)
_HANDLE_P = POINTER(c_void_p)

# Biblioteca cargada de forma perezosa (una sola vez por proceso).
_LIB: ctypes.CDLL | None = None

#: Funciones extendidas que ``capabilities()`` reporta (contrato estable).
_CAPABILITY_NAMES: tuple[str, ...] = (
    "ruscadb_open_opts",
    "ruscadb_create_index",
    "ruscadb_update_record",
    "ruscadb_delete_record",
    "ruscadb_get_record",
    "ruscadb_put_blob",
    "ruscadb_get_blob",
    "ruscadb_gc_blobs",
    "ruscadb_last_lsn",
    "ruscadb_integrity_check",
    "ruscadb_backup",
    "ruscadb_explain",
    "ruscadb_execute_at",
    "ruscadb_open_encrypted",
    "ruscadb_alter_table",
    "ruscadb_quantize",
    "ruscadb_search_bq",
    "ruscadb_prepare",
    "ruscadb_execute_prepared",
    "ruscadb_search_quantized",
    "ruscadb_search_filtered",
)


class RuscadbError(RuntimeError):
    """Error devuelto por el C-ABI de RuscaDB."""

    def __init__(self, code: int, message: str) -> None:
        """Inicializa el error con el codigo y el mensaje del ABI.

        Args:
            code: Codigo de retorno devuelto por el ABI.
            message: Mensaje legible obtenido con ``ruscadb_last_error``.
        """
        super().__init__(f"ruscadb: codigo {code}: {message}")
        self.code = code
        self.message = message


def _library_names() -> list[str]:
    """Nombres candidatos del artefacto dinamico segun la plataforma."""
    if sys.platform.startswith("win"):
        return ["ruscadb_ffi.dll", "ruscadb.dll"]
    if sys.platform == "darwin":
        return ["libruscadb_ffi.dylib", "libruscadb.dylib"]
    return ["libruscadb_ffi.so", "libruscadb.so"]


def _library_candidates(path: str | os.PathLike[str] | None) -> list[Path]:
    """Construye las rutas probables de la biblioteca en orden de prioridad.

    Args:
        path: Ruta explicita indicada por el llamador, o None.

    Returns:
        Lista de rutas candidatas a probar.
    """
    candidates: list[Path] = []
    if path is not None:
        candidates.append(Path(path))
    explicit = os.environ.get("RUSCADB_FFI_LIB")
    if explicit:
        candidates.append(Path(explicit))
    # buscar en el directorio del propio modulo (dll embebida)
    _self_dir = Path(__file__).resolve().parent
    for _name in _library_names():
        candidates.append(_self_dir / _name)
    for profile in ("debug", "release"):
        for name in _library_names():
            candidates.append(Path("target") / profile / name)
    # rutas del proyecto RuscaDB via env (portable, ADR-0035)
    rusca_root = os.environ.get("RUSCADB_ROOT")
    if rusca_root:
        for profile in ("debug", "release"):
            for name in _library_names():
                candidates.append(Path(rusca_root) / "target" / profile / name)
    return candidates


def _locate_library(path: str | os.PathLike[str] | None) -> Path:
    """Encuentra la primera biblioteca existente.

    Args:
        path: Ruta explicita indicada por el llamador, o None.

    Returns:
        La ruta de la biblioteca encontrada.

    Raises:
        FileNotFoundError: si ninguna candidata existe.
    """
    candidates = _library_candidates(path)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    searched = ", ".join(str(candidate) for candidate in candidates)
    raise FileNotFoundError(
        "no se encontro la biblioteca del C-ABI; compila con "
        f"`cargo build -p ruscadb-ffi` o define RUSCADB_FFI_LIB (probadas: {searched})"
    )


def _bind_core(library: ctypes.CDLL) -> None:
    """Enlaza las firmas de las funciones basicas del C-ABI."""
    library.ruscadb_open.argtypes = [c_char_p, c_uint32, _HANDLE_P]
    library.ruscadb_open.restype = c_int
    library.ruscadb_read_page.argtypes = [c_void_p, c_uint64, _U8P, c_size_t]
    library.ruscadb_read_page.restype = c_int
    library.ruscadb_write_page.argtypes = [c_void_p, c_uint64, _U8P, c_size_t]
    library.ruscadb_write_page.restype = c_int
    library.ruscadb_commit.argtypes = [c_void_p]
    library.ruscadb_commit.restype = c_int
    library.ruscadb_close.argtypes = [c_void_p]
    library.ruscadb_close.restype = c_int
    library.ruscadb_execute_len.argtypes = [c_void_p, c_char_p]
    library.ruscadb_execute_len.restype = c_size_t
    library.ruscadb_execute.argtypes = [c_void_p, c_char_p, c_char_p, c_size_t]
    library.ruscadb_execute.restype = c_int
    library.ruscadb_create_table.argtypes = [c_void_p, c_char_p, c_char_p]
    library.ruscadb_create_table.restype = c_int
    library.ruscadb_insert_record.argtypes = [c_void_p, c_char_p, c_char_p]
    library.ruscadb_insert_record.restype = c_int
    library.ruscadb_list_tables.argtypes = [c_void_p, ctypes.c_char_p, c_size_t]
    library.ruscadb_list_tables.restype = c_int
    library.ruscadb_last_inserted_id.argtypes = [ctypes.c_char_p, c_size_t]
    library.ruscadb_last_inserted_id.restype = c_size_t
    library.ruscadb_last_error.argtypes = [c_char_p, c_size_t]
    library.ruscadb_last_error.restype = c_size_t


def load_library(path: str | os.PathLike[str] | None = None) -> ctypes.CDLL:
    """Carga la biblioteca del C-ABI y enlaza sus firmas.

    Args:
        path: Ruta explicita de la biblioteca; si es None se busca en
            ``RUSCADB_FFI_LIB`` y en ``target/{debug,release}``.

    Returns:
        La biblioteca cargada con ``argtypes``/``restype`` configurados.

    Raises:
        FileNotFoundError: si no se encuentra la biblioteca.
    """
    library = ctypes.CDLL(str(_locate_library(path)))
    _bind_core(library)
    _bind_extended(library)
    return library


def _bind_optional(
    library: ctypes.CDLL,
    name: str,
    argtypes: list[Any],
    restype: Any,
) -> bool:
    """Enlaza una funcion del ABI solo si la DLL la exporta.

    Permite que una DLL antigua siga funcionando con las funciones basicas
    mientras el adaptador degrada las capacidades extendidas.

    Args:
        library: Biblioteca ya cargada.
        name: Nombre del simbolo C.
        argtypes: Tipos de los argumentos.
        restype: Tipo de retorno.

    Returns:
        True si el simbolo existe y quedo enlazado.
    """
    symbol = getattr(library, name, None)
    if symbol is None:
        return False
    symbol.argtypes = argtypes
    symbol.restype = restype
    return True


def _bind_extended_rows(library: ctypes.CDLL) -> None:
    """Enlaza las funciones extendidas de apertura y filas."""
    _bind_optional(
        library,
        "ruscadb_open_opts",
        [c_char_p, c_uint32, c_char_p, c_int, _HANDLE_P],
        c_int,
    )
    _bind_optional(library, "ruscadb_create_index", [c_void_p, c_char_p, c_char_p], c_int)
    _bind_optional(
        library,
        "ruscadb_update_record",
        [c_void_p, c_char_p, c_char_p, c_char_p],
        c_int,
    )
    _bind_optional(
        library, "ruscadb_delete_record", [c_void_p, c_char_p, c_char_p], c_int
    )
    _bind_optional(library, "ruscadb_last_affected", [], ctypes.c_int64)
    _bind_optional(
        library,
        "ruscadb_get_record",
        [c_void_p, c_char_p, c_char_p, c_char_p, c_size_t],
        c_int,
    )


def _bind_extended_blobs(library: ctypes.CDLL) -> None:
    """Enlaza las funciones extendidas del blob store."""
    _bind_optional(
        library,
        "ruscadb_put_blob",
        [c_void_p, _U8P, c_size_t, c_char_p, c_size_t],
        c_int,
    )
    _bind_optional(library, "ruscadb_blob_len", [c_void_p, c_char_p], c_size_t)
    _bind_optional(
        library, "ruscadb_get_blob", [c_void_p, c_char_p, _U8P, c_size_t], c_int
    )
    _bind_optional(library, "ruscadb_gc_blobs", [c_void_p], c_int)


def _bind_extended_ops(library: ctypes.CDLL) -> None:
    """Enlaza las funciones extendidas operacionales (LSN, backup, etc.)."""
    _bind_optional(library, "ruscadb_last_lsn", [c_void_p], c_uint64)
    _bind_optional(
        library, "ruscadb_integrity_check", [c_void_p, c_char_p, c_size_t], c_int
    )
    _bind_optional(library, "ruscadb_backup", [c_void_p, c_char_p], c_int)
    _bind_optional(
        library, "ruscadb_explain", [c_void_p, c_char_p, c_char_p, c_size_t], c_int
    )
    _bind_optional(
        library, "ruscadb_execute_at", [c_void_p, c_char_p, c_uint64, c_char_p, c_size_t], c_int
    )
    _bind_optional(
        library, "ruscadb_open_encrypted", [c_char_p, c_uint32, c_char_p, _HANDLE_P], c_int
    )
    _bind_optional(
        library, "ruscadb_alter_table", [c_void_p, c_char_p, c_char_p, c_int], c_int
    )


def _bind_extended_quantize(library: ctypes.CDLL) -> None:
    """Enlaza las funciones extendidas de cuantizacion RaBitQ."""
    _bind_optional(
        library,
        "ruscadb_quantize",
        [ctypes.POINTER(ctypes.c_float), c_size_t, c_size_t,
         ctypes.POINTER(ctypes.c_ubyte), c_size_t,
         ctypes.POINTER(ctypes.c_float), c_size_t],
        c_int,
    )


def _bind_extended_search(library: ctypes.CDLL) -> None:
    """Enlaza las funciones extendidas de busqueda KNN."""
    _bind_optional(
        library,
        "ruscadb_search_bq",
        [c_void_p, c_char_p, ctypes.POINTER(ctypes.c_float), c_size_t,
         c_size_t, c_size_t, c_char_p, c_size_t],
        c_int,
    )
    _bind_optional(
        library,
        "ruscadb_search_quantized",
        [c_void_p, c_char_p, ctypes.POINTER(ctypes.c_float), c_size_t,
         c_size_t, c_char_p, c_size_t],
        c_int,
    )
    _bind_optional(
        library,
        "ruscadb_search_filtered",
        [c_void_p, c_char_p, ctypes.POINTER(ctypes.c_float), c_size_t,
         c_size_t, c_char_p, c_char_p, c_size_t],
        c_int,
    )


def _bind_extended(library: ctypes.CDLL) -> None:
    """Enlaza las funciones extendidas (opcionales) del C-ABI."""
    _bind_extended_rows(library)
    _bind_extended_blobs(library)
    _bind_extended_ops(library)
    _bind_extended_quantize(library)
    _bind_extended_search(library)


def _lib() -> ctypes.CDLL:
    """Devuelve la biblioteca global, cargandola en el primer uso."""
    global _LIB
    if _LIB is None:
        _LIB = load_library()
    return _LIB


def last_error() -> str:
    """Devuelve el ultimo mensaje de error del hilo actual.

    Returns:
        El mensaje en UTF-8 (vacio si no hay error registrado).
    """
    library = _lib()
    length = int(library.ruscadb_last_error(None, 0))
    if length <= 0:
        return ""
    buffer = ctypes.create_string_buffer(length + 1)
    library.ruscadb_last_error(buffer, c_size_t(len(buffer)))
    return buffer.value.decode("utf-8", errors="replace")


def _check(code: int) -> None:
    """Convierte un codigo del ABI en excepcion si no es ``RC_OK``.

    Args:
        code: Codigo de retorno del ABI.

    Raises:
        RuscadbError: si ``code`` es distinto de ``RC_OK``.
    """
    if code != RC_OK:
        raise RuscadbError(code, last_error())


def _require(name: str) -> None:
    """Verifica que la DLL exporte una funcion extendida.

    Args:
        name: Simbolo C requerido.

    Raises:
        RuscadbError: si la DLL cargada no lo exporta (version antigua).
    """
    if getattr(_lib(), name, None) is None:
        raise RuscadbError(
            RC_DOMAIN_ERROR,
            f"la DLL de RuscaDB no exporta {name}; recompila con "
            "`cargo build -p ruscadb-ffi`",
        )


def capabilities() -> dict[str, bool]:
    """Devuelve que funciones extendidas expone la DLL cargada.

    Si la biblioteca no esta disponible en la plataforma (p. ej. Linux sin
    artefacto compilado), devuelve todas las capacidades en ``False`` en lugar
    de lanzar: el import del paquete y los smokes de instalacion deben pasar.

    Returns:
        Mapa ``nombre -> disponible`` para las capacidades extendidas.
    """
    try:
        library = _lib()
    except (OSError, ImportError):
        return {name: False for name in _CAPABILITY_NAMES}
    return {
        name: getattr(library, name, None) is not None
        for name in _CAPABILITY_NAMES
    }
