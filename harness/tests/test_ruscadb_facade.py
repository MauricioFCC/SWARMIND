"""Contrato de la fachada ``harness.memory_rag.ruscadb`` (SP-18, strangler).

WHAT: congela la API publica y los re-exports privados del wrapper ctypes de
RuscaDB tras dividirlo en submodulos <= 500 lineas. WHY: cualquier consumo
``from harness.memory_rag.ruscadb import X`` debe seguir funcionando identico.
WHERE: tests unitarios sin DLL real salvo el smoke opcional con binario.
"""

from __future__ import annotations

import inspect
import json
import time
from pathlib import Path

import pytest

from harness.memory_rag import (
    ruscadb,
    ruscadb_core,
    ruscadb_loading,
    ruscadb_operations,
    ruscadb_records,
    ruscadb_vectors,
)
from harness.memory_rag.ruscadb import RuscadbError

_SIMBOLOS_PUBLICOS = [
    "PAGE_SIZE", "RC_BUFFER_TOO_SMALL", "RC_DOMAIN_ERROR", "RC_INVALID_HANDLE",
    "RC_NULL_POINTER", "RC_OK", "RC_PANIC", "RuscadbError", "backup", "blob_len",
    "capabilities", "close", "commit", "create_index", "create_table",
    "delete_record", "execute", "execute_at", "explain", "gc_blobs", "get_blob",
    "get_record", "insert_record", "integrity_check", "last_affected",
    "last_error", "last_inserted_id", "last_lsn", "list_tables", "load_library",
    "open", "open_encrypted", "open_with_options", "put_blob", "read_page",
    "search_bq", "search_filtered", "search_quantized", "update_record",
    "write_page",
]

_SIMBOLOS_ADICIONALES = [
    "alter_table_add_column", "quantize", "_LIB", "_CAPABILITY_NAMES", "_lib",
    "_check", "_require", "_bind_extended", "_bind_optional", "_locate_library",
    "_library_candidates", "_library_names", "_open_once", "_parse_bq_hits",
    "_search_bq_payload", "_run_quantize",
]

_SUBMODULOS = (
    ruscadb_loading, ruscadb_core, ruscadb_operations,
    ruscadb_records, ruscadb_vectors,
)


class TestFachadaRuscadb:
    """Superficie publica y firmas historicas de la fachada."""

    def test_all_publico_igual_al_original(self) -> None:
        """``__all__`` conserva exactamente los 40 simbolos historicos."""
        assert ruscadb.__all__ == _SIMBOLOS_PUBLICOS

    def test_reexporta_publicos_y_privados(self) -> None:
        """Todo simbolo consumible via modulo sigue presente en la fachada."""
        faltantes = [
            nombre
            for nombre in (*_SIMBOLOS_PUBLICOS, *_SIMBOLOS_ADICIONALES)
            if not hasattr(ruscadb, nombre)
        ]
        assert faltantes == []

    def test_submodulos_comparten_objetos(self) -> None:
        """Los re-exports apuntan al mismo objeto que el submodulo origen."""
        assert ruscadb.load_library is ruscadb_loading.load_library
        assert ruscadb.open is ruscadb_core.open
        assert ruscadb.backup is ruscadb_operations.backup
        assert ruscadb.update_record is ruscadb_records.update_record
        assert ruscadb.search_bq is ruscadb_vectors.search_bq
        assert ruscadb.RuscadbError is RuscadbError

    def test_firmas_publicas_intactas(self) -> None:
        """Parametros y defaults de las funciones clave no cambian."""
        assert list(inspect.signature(ruscadb.open).parameters) == [
            "data_path", "pool_capacity",
        ]
        assert inspect.signature(ruscadb.open).parameters["pool_capacity"].default == 8
        assert list(inspect.signature(ruscadb.open_with_options).parameters) == [
            "data_path", "pool_capacity", "blob_path", "readonly",
        ]
        assert inspect.signature(
            ruscadb.search_bq
        ).parameters["oversample"].default == 3
        assert list(inspect.signature(ruscadb.update_record).parameters) == [
            "handle", "table", "rid", "scalars",
        ]
        assert list(inspect.signature(ruscadb.quantize).parameters) == ["vectors", "dim"]
        assert inspect.signature(
            ruscadb.alter_table_add_column
        ).parameters["type_code"].default == 2

    def test_error_conserva_codigo_y_mensaje(self) -> None:
        """``RuscadbError`` mantiene atributos y formato del mensaje."""
        exc = RuscadbError(3, "fallo")
        assert exc.code == 3
        assert exc.message == "fallo"
        assert "ruscadb: codigo 3: fallo" in str(exc)


class TestTrozosExtraidos:
    """Helpers puros de los submodulos nuevos."""

    def test_parse_bq_hits_filtra_no_dicts(self) -> None:
        """Solo sobreviven los hits que son diccionarios."""
        text = json.dumps([{"id": "a", "distance": 1.0}, 7, "x", None])
        assert ruscadb_vectors._parse_bq_hits(text, json) == [
            {"id": "a", "distance": 1.0}
        ]
        assert ruscadb_vectors._parse_bq_hits("", json) == []

    def test_retry_reintenta_bloqueo_transitorio(self, monkeypatch) -> None:
        """Un ``base en uso`` transitorio se reintenta y devuelve el handle."""
        monkeypatch.setattr(time, "sleep", lambda *_args: None)
        intentos: list[int] = []

        def operacion():
            intentos.append(1)
            if len(intentos) == 1:
                raise RuscadbError(3, "base en uso")
            return "handle"

        assert ruscadb_core._retry_while_locked(operacion, "fallback") == "handle"
        assert len(intentos) == 2

    def test_retry_relanza_error_no_transitorio(self, monkeypatch) -> None:
        """Un error ajeno al bloqueo se propaga sin reintentar."""
        monkeypatch.setattr(time, "sleep", lambda *_args: None)

        def operacion():
            raise RuscadbError(3, "tabla corrupta")

        with pytest.raises(RuscadbError, match="tabla corrupta"):
            ruscadb_core._retry_while_locked(operacion, "fallback")

    def test_capabilities_degrada_sin_dll(self, monkeypatch) -> None:
        """Sin biblioteca cargable todas las capacidades quedan en False."""
        def sin_dll():
            raise OSError("sin dll")

        monkeypatch.setattr(ruscadb_loading, "_lib", sin_dll)
        caps = ruscadb_loading.capabilities()
        assert caps == {nombre: False for nombre in ruscadb._CAPABILITY_NAMES}

    def test_nombres_de_biblioteca_por_plataforma(self, monkeypatch) -> None:
        """Los nombres candidatos dependen de ``sys.platform``."""
        monkeypatch.setattr(ruscadb_loading.sys, "platform", "win32")
        assert "ruscadb_ffi.dll" in ruscadb_loading._library_names()
        monkeypatch.setattr(ruscadb_loading.sys, "platform", "linux")
        assert "libruscadb_ffi.so" in ruscadb_loading._library_names()


class TestSmokeBinario:
    """Smoke opcional contra el binario versionado de la plataforma."""

    def test_carga_y_capacidades_core(self) -> None:
        """La DLL presente expone las funciones extendidas core."""
        memory_dir = Path(ruscadb_loading.__file__).resolve().parent
        presentes = list(memory_dir.glob("ruscadb_ffi.*"))
        if not any(p.suffix in {".dll", ".so", ".dylib"} for p in presentes):
            pytest.skip("sin binario RuscaDB en esta plataforma")
        assert ruscadb.load_library() is not None
        caps = ruscadb.capabilities()
        for nombre in (
            "ruscadb_open_opts",
            "ruscadb_create_index",
            "ruscadb_update_record",
            "ruscadb_delete_record",
            "ruscadb_get_record",
            "ruscadb_integrity_check",
            "ruscadb_backup",
        ):
            assert caps.get(nombre), f"ABI incompleto: falta {nombre}"
