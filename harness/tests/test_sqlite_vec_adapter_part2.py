"""Tests para SQLiteVecAdapter — backend vectorial portable (sqlite-vec o fallback).

Cubre:
- Lifecycle (initialize, close, is_connected, context manager)
- Gestion de colecciones (create, delete, list, get, exists)
- Insercion de vectores (add_vector, batch_add, add_vectors)
- Busqueda kNN con cosine similarity
- CRUD de vectores individuales (get, delete, count)
- Utilidades (_l2_normalize, _cosine_similarity, _vec_table_name)
- Excepciones (DimensionMismatchError, CollectionNotFoundError)
"""


from __future__ import annotations

import numpy as np
import pytest

from harness.memory_rag.sqlite_vec_adapter import SQLiteVecAdapter
from harness.memory_rag.sqlite_vec_utils import (
    CollectionMeta,
    VectorRecord,
)


def make_adapter(dim: int = 8) -> SQLiteVecAdapter:
    """Crea un adapter inicializado en :memory:."""
    a = SQLiteVecAdapter(db_path=":memory:", dimension=dim)
    a.initialize()
    return a


def random_vec(dim: int = 8, seed: int = 0) -> np.ndarray:
    """Vector aleatorio normalizado."""
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(dim).astype(np.float32)
    return v / np.linalg.norm(v)


class TestSQLiteVecDTOs:
    """Tests de VectorRecord y CollectionMeta."""

    def test_vector_record_creation(self):
        """VectorRecord se crea con los campos correctos."""
        vec = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        rec = VectorRecord(id="v1", vector=vec, metadata={"k": 1}, collection="c1")
        assert rec.id == "v1"
        assert np.array_equal(rec.vector, vec)
        assert rec.metadata == {"k": 1}
        assert rec.collection == "c1"
        assert rec.created_at > 0

    def test_vector_record_validates_vector_type(self):
        """VectorRecord rechaza vector que no sea np.ndarray."""
        with pytest.raises(TypeError, match="np.ndarray"):
            VectorRecord(id="v1", vector=[1.0, 0.0, 0.0])  # type: ignore[arg-type]

    def test_vector_record_preserves_dtype(self):
        """VectorRecord preserva el dtype del vector original."""
        vec32 = np.array([1.0, 0.0, 0.0], dtype=np.float32)
        rec = VectorRecord(id="v1", vector=vec32)
        assert rec.vector.dtype == np.float32

    def test_collection_meta_defaults(self):
        """CollectionMeta con defaults razonables."""
        meta = CollectionMeta(name="c1", dimension=8)
        assert meta.name == "c1"
        assert meta.dimension == 8
        assert meta.size == 0
        assert meta.created_at > 0
