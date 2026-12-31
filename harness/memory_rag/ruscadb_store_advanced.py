"""Operaciones avanzadas y ciclo de vida de RuscaDBStore (mixin SP-18)."""

from __future__ import annotations

import json
from typing import Any, cast

from .ruscadb import RuscadbError, close, commit, execute
from .ruscadb_store_shared import (
    _GRAPH_STATS_LIMIT,
    _OPEN_LOCK,
    _escape_literal,
    _safe_ident,
    logger,
)


class _AdvancedMixin:
    """Operaciones avanzadas y ciclo de vida de RuscaDBStore (mixin SP-18)."""

    _handle: Any
    _pool_capacity: Any
    _unwrap_scalar: Any
    _parse_rows: Any
    _text_column: Any
    get_record: Any
    list_collections: Any
    full_text_search: Any
    _init_paths: Any
    _init_governance: Any
    _init_tuning: Any
    _init_pool: Any
    _init_telemetry: Any
    _ensure_collections: Any

    def rerank(
        self, collection: str, query: str, candidates: list[dict[str, Any]], top_k: int = 5
    ) -> list[dict[str, Any]]:
        """Rerankea candidatos con ColBERT-style MaxSim (Spec ruscadb-colbert-rerank).

        Args:
            collection: Coleccion origen (informativa).
            query: Consulta.
            candidates: Candidatos a rerankear.
            top_k: Numero de resultados.

        Returns:
            Lista rerankeada.
        """
        from .colbert_rerank import rerank as _rerank

        return _rerank(query, candidates, top_k=top_k)

    def _rid_map_pairs(self, collection: str, limit: int) -> dict[str, str]:
        """Lee el mapeo ULID -> id logico de una coleccion en una consulta.

        Args:
            collection: Coleccion origen.
            limit: Maximo de filas.

        Returns:
            Mapa ULID -> id logico.

        Raises:
            RuscadbError: Si la consulta del mapeo interno falla.
        """
        rows = execute(
            self._handle,
            "SELECT id, rid FROM _rid_map "  # nosec B608
            f"WHERE collection = '{_escape_literal(collection)}' LIMIT {int(limit)}",
        )
        parsed = json.loads(rows) if isinstance(rows, str) else rows
        pairs: dict[str, str] = {}
        for row in parsed or []:
            rid = self._unwrap_scalar(row.get("rid"))
            logical = self._unwrap_scalar(row.get("id"))
            if rid:
                pairs[str(rid)] = str(logical or rid)
        return pairs

    @staticmethod
    def _out_edge_targets(record: dict[str, Any]) -> list[str]:
        """ULIDs destino de ``record['edges']['out']``.

        Args:
            record: Registro crudo de ``get_record``.

        Returns:
            Lista de ULIDs destino (ignora aristas sin ``node``).
        """
        edges = (record.get("edges") or {}).get("out") or []
        targets: list[str] = []
        for edge in edges:
            target = edge.get("node") if isinstance(edge, dict) else None
            if isinstance(target, str) and target:
                targets.append(target)
        return targets

    def _graph_adjacency(self, collection: str, limit: int) -> dict[str, list[str]]:
        """Construye la adyacencia real del grafo de una coleccion.

        Las aristas se piden registro a registro porque ni ``SELECT *`` ni
        ``TRAVERSE edges`` exponen la columna ``edges`` (solo ``get_record``).

        Args:
            collection: Coleccion origen.
            limit: Maximo de nodos escaneados (acota el coste FFI).

        Returns:
            Mapa id logico -> lista de ids destino (ULID si no esta mapeado).

        Raises:
            RuscadbError: Si la consulta del mapeo interno falla.
        """
        rid_to_logical = self._rid_map_pairs(collection, limit)
        adj: dict[str, list[str]] = {node: [] for node in rid_to_logical.values()}
        for rid, logical in rid_to_logical.items():
            record = self.get_record(collection, rid)
            if not record:
                continue
            for target in self._out_edge_targets(record):
                adj[logical].append(rid_to_logical.get(target, target))
        return adj

    def graph_stats(self, collection: str, limit: int = _GRAPH_STATS_LIMIT) -> dict[str, float]:
        """Calcula PageRank sobre las aristas reales del grafo (Spec ruscadb-graph-algorithms).

        Args:
            collection: Coleccion origen.
            limit: Maximo de nodos escaneados (acota el coste FFI).

        Returns:
            Mapa id logico -> score PageRank. Vacio si la coleccion no tiene
            aristas o si el motor falla (el fallo se registra como warning).
        """
        from .graph_algorithms import pagerank

        tope = max(1, int(limit))
        try:
            adj = self._graph_adjacency(collection, tope)
        except RuscadbError as exc:
            logger.warning("graph_stats en '%s' fallo: %s", collection, exc)
            return {}
        if not any(adj.values()):
            return {}
        if len(adj) >= tope:
            logger.warning("graph_stats '%s': analisis parcial (tope de %d nodos)", collection, tope)
        return pagerank(adj)

    def prepare(self, sql: str) -> str:
        """Registra un SQL en el cache de prepared statements.

        Args:
            sql: Consulta RQL.

        Returns:
            Clave canonica.
        """
        from .prepared_statements import PreparedStatementCache

        cache = getattr(self, "_prepared_cache", None)
        if cache is None:
            cache = PreparedStatementCache()
            self._prepared_cache = cache
        return cache.put(sql)

    def ts_bucket_sql(self, bucket_sec: int, agg: str = "COUNT(*)") -> str:
        """Genera RQL de time_bucket (Spec ruscadb-timeseries)."""
        from .timeseries_helpers import time_bucket_sql

        return time_bucket_sql(self._first_collection(), bucket_sec, agg=agg)

    def _first_collection(self) -> str:
        cols = self.list_collections()
        return cols[0] if cols else "memory"

    def execute_at(self, sql: str, snapshot_tx_id: int = 0) -> list[Any]:
        """Ejecuta RQL en un snapshot historico (time travel, SPEC-0129).

        Args:
            sql: Consulta RQL.
            snapshot_tx_id: TxId (LSN); 0 = actual.

        Returns:
            Filas visibles en ese snapshot.
        """
        from .ruscadb import execute_at as _execute_at

        try:
            return _execute_at(self._handle, sql, snapshot_tx_id)
        except RuscadbError as exc:
            logger.warning("execute_at fallo: %s", exc)
            return []

    @classmethod
    def open_encrypted_store(
        cls, db_path: str, passphrase: str, *, blob_path: str | None = None,
        pool_capacity: int | None = None,
    ) -> Any:
        """Abre (o crea) un store cifrado con passphrase (Argon2id + AEAD).
        Args:
            db_path: Ruta de la base cifrada.
            passphrase: Secreto del usuario (nunca se persiste).
            blob_path: Directorio de blobs (None = hermano de la base).
            pool_capacity: Marcos del buffer pool (None = default).
        Returns:
            Instancia de RuscaDBStore sobre el handle cifrado.
        Raises:
            RuscadbError: Si la passphrase es incorrecta o el archivo no es
                una base cifrada valida.
        """
        from .ruscadb import open_encrypted as _open_encrypted
        store = cls.__new__(cls)
        store._init_paths(str(db_path), False, blob_path, False)
        store._init_governance(None, None, None, 0, None)
        store._init_tuning(None, False)
        store._init_pool(pool_capacity, None)
        store._init_telemetry()
        store._handle = _open_encrypted(
            str(db_path), passphrase, pool_capacity=store._pool_capacity,
        )
        store._ensure_collections()
        return store

    def fts_search_mode(
        self, collection: str, query: str, mode: str = "exact", top_k: int = 10
    ) -> list[dict[str, Any]]:
        """FTS con modo (exact/phrase/fuzzy) â€” Spec ruscadb-fts-advanced.

        Args:
            collection: Coleccion.
            query: Texto.
            mode: 'exact', 'fuzzy', 'phrase'.
            top_k: Limite.

        Returns:
            Resultados normalizados.
        """
        if mode == "phrase":
            return self._fts_phrase_search(collection, query, top_k)
        if mode == "fuzzy":
            return self._fts_fuzzy_search(collection, query, top_k)
        return cast(
            list[dict[str, Any]],
            self.full_text_search(collection, query, top_k=top_k),
        )

    def _fts_phrase_search(
        self, collection: str, query: str, top_k: int,
    ) -> list[dict[str, Any]]:
        """Ejecuta FTS en modo phrase con el texto entre comillas.

        Args:
            collection: Coleccion.
            query: Texto de busqueda.
            top_k: Limite de resultados.

        Returns:
            Resultados normalizados y puntuados.
        """
        q = '"' + query + '"'
        try:
            rows = execute(
                self._handle,
                f"SELECT * FROM {_safe_ident(collection)} WHERE MATCH({self._text_column(collection)}, '{_escape_literal(q)}')",  # nosec B608
            )  # identificador validado y literal escapado
        except RuscadbError as exc:
            logger.warning("fts_search_mode fallo: %s", exc)
            return []
        out = self._parse_rows(rows)
        self._assign_rank_scores(out)
        return cast(list[dict[str, Any]], out[:top_k])

    def _fts_fuzzy_search(
        self, collection: str, query: str, top_k: int,
    ) -> list[dict[str, Any]]:
        """Ejecuta FTS fuzzy client-side por distancia de edicion <= 2.

        Args:
            collection: Coleccion.
            query: Texto de busqueda.
            top_k: Limite de resultados.

        Returns:
            Resultados filtrados y puntuados.
        """
        try:
            rows = execute(self._handle, f"SELECT * FROM {_safe_ident(collection)}")  # nosec B608: identificador validado
        except RuscadbError as exc:
            logger.warning("fts_search_mode fallo: %s", exc)
            return []
        parsed = self._parse_rows(rows)
        q_tokens = query.lower().split()
        filtered = [
            item for item in parsed
            if any(
                self._edit_distance(qt, wt) <= 2
                for qt in q_tokens
                for wt in (item.get("text") or "").lower().split()
            )
        ]
        self._assign_rank_scores(filtered)
        return cast(list[dict[str, Any]], filtered[:top_k])

    @staticmethod
    def _assign_rank_scores(items: list[dict[str, Any]]) -> None:
        """Asigna score descendente por posicion a los resultados.

        Args:
            items: Resultados a puntuar (mutados in-place).
        """
        for rank, item in enumerate(items):
            item["score"] = 1.0 / (rank + 1)

    @staticmethod
    def _edit_distance(a: str, b: str) -> int:
        """Distancia de Levenshtein entre dos strings."""
        if a == b:
            return 0
        if not a:
            return len(b)
        if not b:
            return len(a)
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            cur = [i]
            for j, cb in enumerate(b, 1):
                cost = 0 if ca == cb else 1
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
            prev = cur
        return prev[-1]

    def adaptive_search(self, query: str, top_k: int = 5, collection: str = "memory") -> list[Any]:
        """Retrieval adaptativo (arXiv:2403.14403) sobre este store.

        Args:
            query: Consulta de texto.
            top_k: Numero de resultados.
            collection: Coleccion.

        Returns:
            Lista de resultados ordenados.
        """
        try:
            from .adaptive_retriever import AdaptiveRetriever

            ar = AdaptiveRetriever.from_store(self, collection=collection)
            return ar.retrieve(query, top_k=top_k)
        except Exception as exc:  # noqa: BLE001
            logger.warning("adaptive_search fallo: %s", exc)
            return []

    def _keyword_score(self, text: str, query: str) -> float:
        """Score lexical simple (compatibilidad con LanceVectorStore).

        Args:
            text: Texto donde buscar.
            query: Termino buscado.

        Returns:
            Ocurrencias del termino en el texto.
        """
        if not text or not query:
            return 0.0
        return float(text.lower().count(query.lower()))

    def _commit(self) -> None:
        """Confirma los cambios pendientes (WAL-first)."""
        handle = getattr(self, "_handle", None)
        if handle is None:
            return
        try:
            commit(handle)
        except RuscadbError as exc:
            logger.debug("commit fallo: %s", exc)

    def close(self) -> None:
        """Confirma y cierra el handle del motor (idempotente).

        Marca ``_handle = None`` tras cerrar para que ``__del__`` no vuelva a
        cerrar un indice de handle ya reciclado por otra instancia (doble
        close silencioso que invalidaba stores nuevos en tests/GC).
        """
        handle = getattr(self, "_handle", None)
        if handle is None:
            return
        with _OPEN_LOCK:
            self._commit()
            try:
                close(handle)
            except RuscadbError as exc:
                logger.debug("close fallo: %s", exc)
            finally:
                self._handle = None

    def __del__(self) -> None:
        """Libera el handle (y el lock) si no se cerro explicitamente."""
        try:
            if getattr(self, "_handle", None) is not None:
                self.close()
        except Exception as exc:  # noqa: BLE001 - __del__ nunca debe propagar
            logger.debug(
                "WHAT: cierre implicito fallo; WHY: %s; WHERE: RuscaDBStore.__del__()",
                exc,
            )

    @classmethod
    def from_config(cls, config: Any = None) -> Any:
        """Construye el store desde un MemoryConfig.

        Args:
            config: MemoryConfig opcional.

        Returns:
            Instancia configurada.
        """
        return cast(Any, cls)(config=config)
