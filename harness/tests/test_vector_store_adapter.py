"""
Tests para vector_store_adapter — adaptador abstracto de bases de datos vectoriales.

Cubre:
  - Factory method create_vector_store
  - LanceDBAdapter con mocks
  - ChromaAdapter con mocks
  - QdrantAdapter con mocks
  - Error en backend desconocido
  - SearchResult dataclass
"""

from __future__ import annotations

import sys
import types
from collections.abc import Generator
from typing import Any
from unittest.mock import MagicMock

import pytest

from harness.memory_rag.vector_store_adapter import SearchResult


def _inject_mock_module(name: str) -> MagicMock:
    """Inyecta un MagicMock como modulo en sys.modules.

    Args:
        name: Nombre del modulo (ej: 'lancedb').

    Returns:
        El modulo mock inyectado.
    """
    mod = MagicMock(name=f"mock_{name}")
    # Hacer que el modulo actue como modulo real (no como class/function)
    mod.__spec__ = None
    sys.modules[name] = mod
    return mod

def _inject_real_module(name: str) -> types.ModuleType:
    """Inyecta un ModuleType real en sys.modules (soporta subimports).

    A diferencia de _inject_mock_module, los ModuleType reales
    permiten sub-imports como 'from package.sub import X'.

    Args:
        name: Nombre del modulo (ej: 'qdrant_client').

    Returns:
        El modulo ModuleType inyectado.
    """
    mod = types.ModuleType(name)
    mod.__package__ = name
    mod.__path__ = []  # type: ignore[attr-defined]
    mod.__spec__ = None
    sys.modules[name] = mod
    return mod

@pytest.fixture(autouse=True)
def _clean_sys_modules() -> Generator[None, None, None]:
    """Limpia modulos mock del sys.modules despues de cada test."""
    injected: list[str] = []
    yield
    for m in injected:
        sys.modules.pop(m, None)

class TestSearchResult:
    """Suite de pruebas para el dataclass SearchResult."""

    def test_default_construction(self) -> None:
        """Constructor con solo campos obligatorios."""
        result = SearchResult(id="abc", score=0.95)
        assert result.id == "abc"
        assert result.score == 0.95
        assert result.payload == {}
        assert result.vector is None

    def test_full_construction(self) -> None:
        """Constructor con todos los campos."""
        result = SearchResult(
            id="xyz",
            score=0.85,
            payload={"domain": "test", "source": "unit"},
            vector=[0.1, 0.2, 0.3],
        )
        assert result.id == "xyz"
        assert result.score == 0.85
        assert result.payload == {"domain": "test", "source": "unit"}
        assert result.vector == [0.1, 0.2, 0.3]

    def test_mutable_payload(self) -> None:
        """El payload es mutable post-creacion."""
        result = SearchResult(id="abc", score=0.5)
        result.payload["key"] = "value"
        assert result.payload["key"] == "value"

class TestCreateVectorStore:
    """Suite de pruebas para la funcion factory create_vector_store.

    Cada test inyecta el modulo mock necesario en sys.modules
    antes de importar el modulo bajo test.
    """

    @staticmethod
    def _import_module():
        """Importa (o reimporta) el modulo vector_store_adapter limpio."""
        # Remover del cache para forzar reimportacion limpia
        import harness.memory_rag.vector_store_adapter as vsa
        return vsa

    def test_create_lancedb_adapter(self) -> None:
        """Factory crea LanceDBAdapter correctamente."""
        mock_lancedb = _inject_mock_module("lancedb")
        mock_conn = MagicMock()
        mock_lancedb.connect.return_value = mock_conn

        vsa = self._import_module()
        adapter = vsa.create_vector_store("lancedb", db_path="/tmp/test_lance")

        assert isinstance(adapter, vsa.LanceDBAdapter)
        assert isinstance(adapter, vsa.VectorStoreAdapter)
        mock_lancedb.connect.assert_called_once_with("/tmp/test_lance")

    def test_create_chroma_adapter(self) -> None:
        """Factory crea ChromaAdapter correctamente."""
        mock_chromadb = _inject_mock_module("chromadb")
        mock_client = MagicMock()
        mock_chromadb.PersistentClient.return_value = mock_client

        vsa = self._import_module()
        adapter = vsa.create_vector_store("chroma", db_path="/tmp/test_chroma")

        assert isinstance(adapter, vsa.ChromaAdapter)
        assert isinstance(adapter, vsa.VectorStoreAdapter)
        mock_chromadb.PersistentClient.assert_called_once_with(
            path="/tmp/test_chroma"
        )

    def test_create_qdrant_adapter(self) -> None:
        """Factory crea QdrantAdapter correctamente."""
        # Usar ModuleType real para qdrant_client (soporta subimports)
        qdrant_mod = _inject_real_module("qdrant_client")
        http_mod = _inject_real_module("qdrant_client.http")
        http_mod.models = MagicMock()
        http_mod.models.VectorParams = MagicMock
        http_mod.models.Distance = MagicMock(COSINE="Cosine")
        http_mod.models.PointStruct = MagicMock
        http_mod.models.Filter = MagicMock
        http_mod.models.FieldCondition = MagicMock
        http_mod.models.MatchValue = MagicMock

        qdrant_mod.QdrantClient = MagicMock()
        mock_client_instance = MagicMock()
        qdrant_mod.QdrantClient.return_value = mock_client_instance

        vsa = self._import_module()
        adapter = vsa.create_vector_store(
            "qdrant", host="qdrant.test", port=6334
        )

        assert isinstance(adapter, vsa.QdrantAdapter)
        assert isinstance(adapter, vsa.VectorStoreAdapter)
        qdrant_mod.QdrantClient.assert_called_once_with(
            host="qdrant.test",
            port=6334,
            prefer_grpc=True,
            api_key=None,
        )

    def test_unknown_backend_raises_error(self) -> None:
        """Backend desconocido lanza ValueError con mensaje descriptivo."""
        vsa = self._import_module()
        with pytest.raises(ValueError) as exc_info:
            vsa.create_vector_store("nonexistent_db")
        msg = str(exc_info.value)
        assert "nonexistent_db" in msg
        assert "lancedb" in msg
        assert "chroma" in msg
        assert "qdrant" in msg

    def test_factory_returns_abstract_type(self) -> None:
        """La factory retorna siempre un VectorStoreAdapter."""
        _inject_mock_module("lancedb")
        vsa = self._import_module()
        adapter = vsa.create_vector_store("lancedb")
        assert isinstance(adapter, vsa.VectorStoreAdapter)

class TestLanceDBAdapter:
    """Suite de pruebas para LanceDBAdapter con mocks."""

    @pytest.fixture(autouse=True)
    def _setup_lancedb_mocks(self) -> Generator[None, None, None]:
        """Inyecta modulo lancedb mock antes de cada test y lo limpia."""
        self.mock_lancedb = _inject_mock_module("lancedb")
        self.mock_conn = MagicMock()
        self.mock_table = MagicMock()
        self.mock_conn.create_table.return_value = None
        self.mock_conn.open_table.return_value = self.mock_table
        self.mock_conn.table_names.return_value = ["test_col", "other_col"]
        self.mock_lancedb.connect.return_value = self.mock_conn

        # Importar modulo bajo test
        import harness.memory_rag.vector_store_adapter as vsa

        self.vsa = vsa
        yield
        # cleanup done by _clean_sys_modules

    @pytest.fixture
    def adapter(self) -> Any:
        """Crea LanceDBAdapter con el entorno mockeado."""
        return self.vsa.LanceDBAdapter(db_path="/tmp/test")

    def test_create_collection(self, adapter: Any) -> None:
        """create_collection delega en db.create_table."""
        self.mock_conn.create_table.reset_mock()
        adapter.create_collection("mi_col", dimension=128)
        self.mock_conn.create_table.assert_called_once()
        args, _kwargs = self.mock_conn.create_table.call_args
        assert args[0] == "mi_col"

    def test_add_returns_ids(self, adapter: Any) -> None:
        """add retorna IDs para cada vector insertado."""
        ids = adapter.add(
            collection="test_col",
            vectors=[[0.1, 0.2], [0.3, 0.4]],
            payloads=[{"a": 1}, {"b": 2}],
            ids=["id1", "id2"],
        )
        assert ids == ["id1", "id2"]
        self.mock_conn.open_table.assert_called_with("test_col")

    def test_add_generates_ids_when_missing(self, adapter: Any) -> None:
        """add genera IDs cuando no se proveen."""
        ids = adapter.add(
            collection="test_col",
            vectors=[[0.1, 0.2]],
            payloads=[{"x": 1}],
        )
        assert len(ids) == 1
        assert isinstance(ids[0], str)

    def test_search_returns_search_results(self, adapter: Any) -> None:
        """search retorna lista de SearchResult."""
        self.mock_table.search.return_value.limit.return_value.to_list.return_value = [
            {
                "id": "r1",
                "vector": [0.1, 0.2],
                "_distance": 0.15,
                "domain": "test",
                "score": 5,
            },
            {
                "id": "r2",
                "vector": [0.3, 0.4],
                "_distance": 0.35,
                "domain": "other",
                "score": 3,
            },
        ]

        results = adapter.search(
            collection="test_col",
            vector=[0.5, 0.6],
            top_k=2,
        )
        assert len(results) == 2
        assert all(isinstance(r, self.vsa.SearchResult) for r in results)
        assert results[0].id == "r1"
        assert results[0].score == 0.15
        assert results[0].payload == {"domain": "test", "score": 5}

    def test_search_with_filters(self, adapter: Any) -> None:
        """search aplica post-filtro de metadatos."""
        self.mock_table.search.return_value.limit.return_value.to_list.return_value = [
            {"id": "r1", "_distance": 0.1, "domain": "keep"},
            {"id": "r2", "_distance": 0.2, "domain": "skip"},
            {"id": "r3", "_distance": 0.3, "domain": "keep"},
        ]

        results = adapter.search(
            collection="test_col",
            vector=[0.5, 0.6],
            top_k=5,
            filters={"domain": "keep"},
        )
        assert len(results) == 2
        assert all(r.payload.get("domain") == "keep" for r in results)

    def test_delete(self, adapter: Any) -> None:
        """delete elimina cada ID en la tabla."""
        adapter.delete(collection="test_col", ids=["id1", "id2"])
        assert self.mock_table.delete.call_count == 2

    def test_list_collections(self, adapter: Any) -> None:
        """list_collections retorna nombres de tabla."""
        cols = adapter.list_collections()
        assert cols == ["test_col", "other_col"]

    def test_create_collection_failure(self, adapter: Any) -> None:
        """create_collection lanza RuntimeError si falla."""
        self.mock_conn.create_table.side_effect = Exception("boom")
        with pytest.raises(RuntimeError, match="no se pudo crear coleccion"):
            adapter.create_collection("fail_col")
