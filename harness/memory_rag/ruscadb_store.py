"""Adaptador RuscaDB: usa el potencial completo del motor (multi-modelo).

Cubre las capacidades del motor expuestas por el C-ABI extendido:

- relacional: escalares tipados, indices secundarios (``create_index``);
- documental: metadata JSON persistida y consultable;
- vectorial: KNN/HNSW sobre embeddings ``float32``;
- texto: FTS BM25 (``MATCH``) con columna ``text``;
- grafo: aristas tipadas + ``TRAVERSE edges DEPTH n``;
- multimodal: blob store content-addressed (``put_blob``/``get_blob``);
- MVCC: update/delete por ``RecordId`` con visibilidad por snapshot;
- operacional: ``integrity_check``, backup online, ``explain`` y ``last_lsn``.

Degrada con elegancia si la DLL cargada no exporta las funciones extendidas:
en ese caso usa solo el subconjunto disponible.

SP-18: la implementacion de :class:`RuscaDBStore` se reparte en mixins
(``ruscadb_store_*.py``) y esta fachada re-exporta la API publica e interna
para conservar ``from harness.memory_rag.ruscadb_store import X``.
"""

from __future__ import annotations

import datetime as _dt
import json
import logging
import math
import os
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import numpy as np

from harness.observability.latency import LatencyWindow

from .ruscadb import (
    RC_DOMAIN_ERROR,
    RuscadbError,
    capabilities,
    close,
    commit,
    create_index,
    create_table,
    delete_record,
    execute,
    explain,
    gc_blobs,
    get_blob,
    get_record,
    insert_record,
    integrity_check,
    last_inserted_id,
    last_lsn,
    list_tables,
    put_blob,
    search_bq,
    search_filtered,
    search_quantized,
    update_record,
)
from .ruscadb import (
    backup as rdb_backup,
)
from .ruscadb import (
    open_with_options as rdb_open_opts,
)
from .ruscadb_operations import alter_table_add_column
from .ruscadb_store_advanced import _AdvancedMixin
from .ruscadb_store_core import _CoreMixin
from .ruscadb_store_ops import _OpsMixin
from .ruscadb_store_records import _RecordsMixin
from .ruscadb_store_retrieval import _RetrievalMixin
from .ruscadb_store_search import _SearchMixin
from .ruscadb_store_semantic_cache import _SemanticCacheMixin
from .ruscadb_store_shared import (
    _DEFAULT_COLLECTIONS,
    _GOVERNANCE_COLUMNS,
    _GRAPH_STATS_LIMIT,
    _IDENT_RE,
    _INJECTION_MARKERS,
    _JSON_COMPACT,
    _LATENCY_OPS,
    _OPEN_LOCK,
    _RRF_K,
    _SCHEMA,
    DEFAULT_HALF_LIFE_DAYS,
    TRUST_TIER_WEIGHTS,
    _escape_literal,
    _looks_like_injection,
    _resolve_ffi,
    _safe_ident,
    _vector_literal,
    logger,
)
from .ruscadb_store_write import _WriteMixin

__all__ = [
    "DEFAULT_HALF_LIFE_DAYS",
    "RC_DOMAIN_ERROR",
    "TRUST_TIER_WEIGHTS",
    "_DEFAULT_COLLECTIONS",
    "_GOVERNANCE_COLUMNS",
    "_GRAPH_STATS_LIMIT",
    "_IDENT_RE",
    "_INJECTION_MARKERS",
    "_JSON_COMPACT",
    "_LATENCY_OPS",
    "_OPEN_LOCK",
    "_RRF_K",
    "_SCHEMA",
    "Any",
    "LatencyWindow",
    "Path",
    "RuscaDBStore",
    "RuscadbError",
    "__all__",
    "_dt",
    "_escape_literal",
    "_looks_like_injection",
    "_resolve_ffi",
    "_safe_ident",
    "_vector_literal",
    "alter_table_add_column",
    "capabilities",
    "close",
    "commit",
    "create_index",
    "create_table",
    "delete_record",
    "execute",
    "explain",
    "gc_blobs",
    "get_blob",
    "get_record",
    "insert_record",
    "integrity_check",
    "json",
    "last_inserted_id",
    "last_lsn",
    "list_tables",
    "logger",
    "logging",
    "math",
    "np",
    "os",
    "put_blob",
    "rdb_backup",
    "rdb_open_opts",
    "re",
    "search_bq",
    "search_filtered",
    "search_quantized",
    "threading",
    "time",
    "update_record",
    "uuid",
]


class RuscaDBStore(
    _CoreMixin,
    _WriteMixin,
    _RecordsMixin,
    _RetrievalMixin,
    _SearchMixin,
    _OpsMixin,
    _SemanticCacheMixin,
    _AdvancedMixin,
):
    """Vector store respaldado por RuscaDB (driving adapter del C-ABI).

    La implementacion vive en mixins bajo ``ruscadb_store_*.py``; esta clase
    solo compone la jerarquia para mantener la API historica intacta.
    """

    #: Contrato de test_vector_store_factory: ``search`` debe vivir en el
    #: ``__dict__`` de la clase adaptadora (no solo en la jerarquia de mixins).
    search = _SearchMixin.search
