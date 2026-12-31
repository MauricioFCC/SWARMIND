"""
Tests extendidos para SemanticCache — cubre paths no cubiertos por test_cache.py.

Cubre:
  - CacheEntry.is_expired() con TTL
  - set() method with various params
  - get_stats() comprehensive
  - clear_expired()
  - _normalize_similarity() for both LanceDB and in-memory
  - clear()
  - get() with custom thresholds
  - _is_expired() static method
  - CacheEntry.to_dict()
"""


from __future__ import annotations

from unittest.mock import patch

import numpy as np

from harness.memory_rag.semantic_cache import (
    SemanticCache,
)


class TestSemanticCacheInit:
    def test_init_with_custom_threshold(self):
        cache = SemanticCache(threshold=0.5)
        assert cache._threshold == 0.5

    def test_init_with_custom_ttl(self):
        cache = SemanticCache(default_ttl=60)
        assert cache._default_ttl == 60

    def test_init_with_custom_embedding_fn(self):
        def _embed(x):
            return np.ones(384, dtype=np.float32)

        custom_fn = _embed
        cache = SemanticCache(embedding_fn=custom_fn)
        result = cache._embedding_fn("test")
        assert np.all(result == 1.0)


class TestSemanticCacheAutoSweep:
    """Barrido probabilístico de entradas expiradas en set() (Item 3).

    ``clear_expired()`` ya es proactivo pero nadie lo invocaba: la coleccion
    ``semantic_cache`` en disco crecia sin cota (138 MB) pese al TTL. El fix
    cablea ``clear_expired()`` cada ``SWEEP_EVERY_N_SETS`` inserts.
    """

    def test_set_triggers_sweep_at_threshold(self, semantic_cache):
        """Al llegar al umbral, set() invoca clear_expired() (barrido)."""
        from harness.memory_rag.semantic_cache import SWEEP_EVERY_N_SETS

        with patch.object(
            semantic_cache, "clear_expired", return_value=0
        ) as sweeper:
            semantic_cache._sets_since_sweep = SWEEP_EVERY_N_SETS - 1
            semantic_cache.set("prompt umbral", "respuesta")
            sweeper.assert_called_once()
        assert semantic_cache._sets_since_sweep == 0  # contador reseteado

    def test_set_does_not_sweep_before_threshold(self, semantic_cache):
        """Por debajo del umbral NO se barre (no escanea en cada insert)."""
        from harness.memory_rag.semantic_cache import SWEEP_EVERY_N_SETS

        with patch.object(
            semantic_cache, "clear_expired", return_value=0
        ) as sweeper:
            semantic_cache._sets_since_sweep = 0
            for i in range(SWEEP_EVERY_N_SETS - 2):
                semantic_cache.set(f"prompt {i}", "respuesta")
            sweeper.assert_not_called()

    def test_sweep_failure_does_not_break_set(self, semantic_cache):
        """Si clear_expired lanza, set() sigue devolviendo True (best-effort)."""
        from harness.memory_rag.semantic_cache import SWEEP_EVERY_N_SETS

        with patch.object(
            semantic_cache, "clear_expired", side_effect=RuntimeError("boom")
        ):
            semantic_cache._sets_since_sweep = SWEEP_EVERY_N_SETS - 1
            result = semantic_cache.set("prompt resiliente", "respuesta")
        assert result is True

    def test_clear_expired_idempotent(self, semantic_cache):
        """Tras un barrido, la segunda llamada retorna 0 (idempotente)."""
        semantic_cache.set("prompt vivo", "respuesta")
        semantic_cache.clear_expired()
        assert semantic_cache.clear_expired() == 0


class TestSemanticCacheContratosFaltantes:
    """Contratos de get()/set() que no estaban cubiertos (mutantes sobrevivientes).

    - ``agent_role`` por defecto es el comodín ``"*"`` (sirve cualquier rol).
    - El rol distinto se filtra (ambos caminos: hash exacto y similitud).
    - ``total_requests`` se **acumula** (no se reasigna a 1).
    """

    def test_get_por_defecto_usa_comodin(self):
        cache = SemanticCache()
        cache.set("p-rol", "respuesta", agent_role="scientist")
        # get() con agent_role="*" (default) debe servir cualquier rol
        assert cache.get("p-rol") == "respuesta"

    def test_get_filtra_rol_distinto(self):
        cache = SemanticCache()
        cache.set("p-rol2", "r2", agent_role="scientist")
        assert cache.get("p-rol2", agent_role="guardian") is None
        assert cache.get("p-rol2", agent_role="scientist") == "r2"

    def test_set_por_defecto_guarda_comodin(self):
        cache = SemanticCache()
        cache.set("p-defecto", "r-defecto")  # agent_role="*" por defecto
        assert cache.get("p-defecto", agent_role="cualquiera") == "r-defecto"

    def test_total_requests_acumula(self):
        cache = SemanticCache()
        cache.set("p-stats", "r-stats")
        for _ in range(3):
            cache.get("p-stats")
        assert cache.get_stats()["total_requests"] == 3

    def test_get_stats_copia_no_aliasa(self):
        """get_stats() devuelve copia: mutarla no toca el estado real."""
        cache = SemanticCache()
        stats = cache.get_stats()
        stats["total_requests"] = 999
        assert cache.get_stats()["total_requests"] == 0
