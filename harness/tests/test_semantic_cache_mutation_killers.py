"""Tests asesinos de mutantes para semantic_cache.core (memory_rag).

Pinchan defaults de inicializacion, validaciones fail-closed/version/rol,
hits exactos y similares, barrido proactivo e invalidacion por version.
"""

from __future__ import annotations

from datetime import UTC, datetime
from unittest.mock import MagicMock

import numpy as np
import pytest

from harness.memory_rag.semantic_cache import (
    DEFAULT_SIMILARITY_THRESHOLD,
    DEFAULT_TTL_SECONDS,
    CacheEntry,
    SemanticCache,
)
from harness.memory_rag.semantic_cache.constants import SWEEP_EVERY_N_SETS


def _cache(**kwargs):
    """Crea SemanticCache con store mock y embedding determinista."""
    store = kwargs.pop("store", None) or MagicMock()
    store._lancedb_available = False
    store._db = None
    store.list_collections.return_value = []
    store.search.return_value = []
    store.insert.return_value = []
    kwargs.setdefault("embedding_fn", lambda _p: np.zeros(4, dtype=np.float32))
    kwargs.setdefault("auto_create_collection", False)
    return SemanticCache(vector_store=store, **kwargs), store


def _fresh_entry(**kwargs) -> CacheEntry:
    """CacheEntry fresca, verificada y sin expirar."""
    defaults = {
        "prompt_hash": "h1", "prompt_text": "p", "response": "r",
        "agent_role": "builder", "created_at": datetime.now(UTC).isoformat(),
        "metadata": {"verified": True},
    }
    defaults.update(kwargs)
    return CacheEntry(**defaults)


def test_init_defaults_y_auto_create(monkeypatch) -> None:
    """Defaults de firma y creacion automatica de coleccion."""
    calls: list[int] = []
    monkeypatch.setattr(
        SemanticCache, "_ensure_collection", lambda self: calls.append(1)
    )
    cache, store = _cache()
    assert cache._threshold == pytest.approx(DEFAULT_SIMILARITY_THRESHOLD)
    assert cache._default_ttl == DEFAULT_TTL_SECONDS
    assert cache._dataset_version == ""
    assert cache._fail_closed is False
    assert cache._adaptive is None
    assert cache._sets_since_sweep == 0
    assert cache._stats == {
        "hits": 0, "misses": 0, "sets": 0,
        "expired": 0, "total_requests": 0,
    }
    assert calls == []
    SemanticCache(
        vector_store=store, embedding_fn=lambda _p: np.zeros(4, dtype=np.float32)
    )
    assert calls == [1]


def test_init_flags_y_get_stats() -> None:
    """Flags explicitos se reflejan en atributos y en get_stats."""
    cache, _ = _cache(
        threshold=0.5, default_ttl=7, dataset_version="v2",
        fail_closed=True, adaptive_threshold=True,
    )
    assert cache._threshold == pytest.approx(0.5)
    assert cache._default_ttl == 7
    assert cache._dataset_version == "v2"
    assert cache._fail_closed is True
    assert cache._adaptive is not None
    stats = cache.get_stats()
    assert stats["hit_rate"] == pytest.approx(0.0)
    assert stats["collection"] == "semantic_cache"
    assert stats["threshold"] == pytest.approx(0.5)
    assert stats["default_ttl_seconds"] == 7
    assert stats["dataset_version"] == "v2"
    assert stats["fail_closed"] is True
    assert stats["adaptive_threshold"] is True
    cache._stats["hits"] = 1
    cache._stats["total_requests"] = 4
    assert cache.get_stats()["hit_rate"] == pytest.approx(25.0)


def test_valid_similar_hit_reglas() -> None:
    """Valida umbral, dict, version, fail-closed, rol y response."""
    cache, _ = _cache(dataset_version="v2", fail_closed=True)
    meta = {
        "response": "ok", "dataset_version": "v2",
        "verified": True, "agent_role": "builder",
    }
    assert cache._is_valid_similar_hit(meta, 0.95, 0.9, "builder") is True
    assert cache._is_valid_similar_hit(meta, 0.9, 0.9, "builder") is True
    assert cache._is_valid_similar_hit(meta, 0.89, 0.9, "builder") is False
    assert cache._is_valid_similar_hit("no-dict", 0.95, 0.9, "builder") is False
    assert cache._is_valid_similar_hit(
        {**meta, "dataset_version": "v1"}, 0.95, 0.9, "builder"
    ) is False
    assert cache._is_valid_similar_hit(
        {**meta, "verified": False}, 0.95, 0.9, "builder"
    ) is False
    assert cache._is_valid_similar_hit(
        {**meta, "agent_role": "other"}, 0.95, 0.9, "builder"
    ) is False
    assert cache._is_valid_similar_hit(meta, 0.95, 0.9, "*") is True
    assert cache._is_valid_similar_hit(
        {**meta, "agent_role": "*"}, 0.95, 0.9, "other"
    ) is True
    assert cache._is_valid_similar_hit(
        {**meta, "response": ""}, 0.95, 0.9, "builder"
    ) is False


def test_try_exact_hit_expirado_y_fail_closed(monkeypatch) -> None:
    """Exact hit expirado borra e incrementa expired; fail-closed filtra."""
    cache, _ = _cache(fail_closed=True)
    expired = _fresh_entry(created_at="2020-01-01T00:00:00+00:00", ttl_seconds=1)
    delete = MagicMock()
    monkeypatch.setattr(cache, "_delete_entry", delete)
    monkeypatch.setattr(cache, "_search_exact", lambda h, r: ("r", expired))
    assert cache._try_exact_hit("p", "builder") is None
    assert cache._stats["expired"] == 1
    delete.assert_called_once_with("h1")
    unverified = _fresh_entry(metadata={})
    monkeypatch.setattr(cache, "_search_exact", lambda h, r: ("r", unverified))
    assert cache._try_exact_hit("p", "builder") is None
    assert cache._stats["hits"] == 0


def test_try_exact_hit_valido(monkeypatch) -> None:
    """Exact hit verificado actualiza contador y devuelve respuesta."""
    cache, _ = _cache(fail_closed=True)
    entry = _fresh_entry()
    update = MagicMock()
    monkeypatch.setattr(cache, "_update_hit_count", update)
    monkeypatch.setattr(cache, "_search_exact", lambda h, r: ("resp", entry))
    assert cache._try_exact_hit("p", "builder") == "resp"
    assert cache._stats["hits"] == 1
    update.assert_called_once_with(entry)


def test_try_similar_entry_expirado_y_hit(monkeypatch) -> None:
    """Similar entry expirado borra; valido actualiza hit y retorna."""
    cache, _ = _cache()
    delete = MagicMock()
    monkeypatch.setattr(cache, "_delete_entry", delete)
    meta = {"prompt_hash": "h1", "response": "r", "created_at": ""}
    assert cache._try_similar_entry(meta, "p", "builder", 0.95) is None
    assert cache._stats["expired"] == 1
    delete.assert_called_once_with("h1")
    update = MagicMock()
    monkeypatch.setattr(cache, "_update_hit_count", update)
    meta_ok = {"prompt_hash": "h2", "response": "ok",
               "created_at": datetime.now(UTC).isoformat()}
    assert cache._try_similar_entry(meta_ok, "p", "builder", 0.95) == "ok"
    assert cache._stats["hits"] == 1
    update.assert_called_once()
    meta_no_hash = {"response": "sin-hash",
                    "created_at": datetime.now(UTC).isoformat()}
    assert cache._try_similar_entry(meta_no_hash, "p", "builder", 0.95) == "sin-hash"


def test_query_similarity_error_y_find_similar(monkeypatch) -> None:
    """Error de store cuenta miss; hit valido devuelve respuesta."""
    cache, store = _cache()
    store.search.side_effect = RuntimeError("boom")
    assert cache._query_similarity("p") is None
    assert cache._stats["misses"] == 1
    store.search.side_effect = None
    store.search.return_value = []
    assert cache._find_similar_hit("p", "builder", 0.9) is None
    meta = {
        "prompt_hash": "h1", "response": "ok", "dataset_version": "",
        "verified": True, "agent_role": "*",
        "created_at": datetime.now(UTC).isoformat(),
    }
    store.search.return_value = [{"score": 0.95, "metadata": meta}]
    monkeypatch.setattr(cache, "_update_hit_count", MagicMock())
    assert cache._find_similar_hit("p", "builder", 0.9) == "ok"


def test_effective_threshold_adaptativo() -> None:
    """Umbral explicito gana al base; adaptativo toma el maximo."""
    cache, _ = _cache(threshold=0.8)
    assert cache._effective_threshold("p", None) == pytest.approx(0.8)
    assert cache._effective_threshold("p", 0.7) == pytest.approx(0.7)
    adaptive = MagicMock()
    adaptive.threshold_for.return_value = 0.95
    cache._adaptive = adaptive
    assert cache._effective_threshold("p", None) == pytest.approx(0.95)
    adaptive.threshold_for.return_value = 0.1
    assert cache._effective_threshold("p", 0.7) == pytest.approx(0.7)


def test_record_feedback_sin_y_con_adaptativo() -> None:
    """Sin umbral adaptativo lanza error tipado; con el delega observe."""
    cache, _ = _cache()
    with pytest.raises(RuntimeError, match="umbral_no_adaptativo"):
        cache.record_feedback("p", True)
    adaptive = MagicMock()
    adaptive.observe.return_value = 0.9
    cache._adaptive = adaptive
    assert cache.record_feedback("p", True) == pytest.approx(0.9)
    adaptive.observe.assert_called_once_with("p", True)


def test_set_default_ttl_y_maybe_sweep(monkeypatch) -> None:
    """set usa ttl por defecto; sweep se dispara cada N sets."""
    cache, store = _cache()
    assert cache.set("p", "r") is True
    assert cache._stats["sets"] == 1
    meta = store.insert.call_args.args[2][0]
    assert meta["ttl_seconds"] == DEFAULT_TTL_SECONDS
    clear = MagicMock(return_value=2)
    monkeypatch.setattr(cache, "clear_expired", clear)
    cache._sets_since_sweep = SWEEP_EVERY_N_SETS - 1
    cache._maybe_sweep()
    assert cache._sets_since_sweep == 0
    clear.assert_called_once()
    cache._sets_since_sweep = SWEEP_EVERY_N_SETS - 1
    cache.clear_expired = MagicMock(side_effect=RuntimeError("x"))
    cache._maybe_sweep()
    assert cache._sets_since_sweep == 0


def test_clear_e_invalidate_version(monkeypatch) -> None:
    """clear limpia coleccion existente; invalidate usa batch o borrado."""
    cache, store = _cache()
    store.list_collections.return_value = ["semantic_cache"]
    assert cache.clear() == 1
    store.delete_collection.assert_called_once_with("semantic_cache")
    store.list_collections.return_value = []
    assert cache.clear() == 0
    store.list_collections.side_effect = RuntimeError("x")
    assert cache.clear() == 0
    store.list_collections.side_effect = None
    cache._list_cache_entries = lambda: [
        {"prompt_hash": "", "dataset_version": "old"},
        {"prompt_hash": "h1", "dataset_version": "old"},
        {"prompt_hash": "h1", "dataset_version": "old"},
        {"prompt_hash": "h2", "dataset_version": "v2"},
    ]
    batch = MagicMock(return_value=1)
    store.semantic_cache_delete_many = batch
    assert cache.invalidate_version("v2") == 1
    batch.assert_called_once_with(["h1"])
    store.semantic_cache_delete_many = None
    delete = MagicMock()
    monkeypatch.setattr(cache, "_delete_entry", delete)
    assert cache.invalidate_version("v2") == 1
    delete.assert_called_once_with("h1")
