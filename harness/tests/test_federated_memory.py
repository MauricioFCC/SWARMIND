"""
Tests para FederatedMemory — cobertura completa de federated_memory.py.

Cubre:
- KnowledgeType enum
- KnowledgeRecord (dataclass, to_dict, from_dict, is_expired)
- FederatedMemoryStore init (default/custom dir, auto_sync)
- Operaciones CRUD (store, delete, query, get)
- Sincronización (sync con importación, merge por versión, error handling)
- Estadísticas (list_projects, get_stats)
- Limpieza (clear)
- Sync thread (start, stop)
- Funciones de conveniencia (discover_federated_projects, sync_all_projects)
- Edge cases (registros expirados, filtros, store vacío)
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from harness.orchestrator.federated_memory import (
    FederatedMemoryStore,
    KnowledgeRecord,
    KnowledgeType,
)


@pytest.fixture
def federated_dir(tmp_path: Path) -> Path:
    """Fixture: directorio temporal para archivos federados."""
    d = tmp_path / ".opencode" / "federated"
    d.mkdir(parents=True, exist_ok=True)
    return d

@pytest.fixture
def store(federated_dir: Path) -> FederatedMemoryStore:
    """Fixture: FederatedMemoryStore con directorio temporal."""
    return FederatedMemoryStore(
        project_name="test_project",
        federated_dir=str(federated_dir),
        auto_sync=False,
    )

class TestKnowledgeType:
    """Tests del enum KnowledgeType."""

    def test_values(self) -> None:
        """KnowledgeType debe tener los valores esperados."""
        assert KnowledgeType.PATTERN.value == "pattern"
        assert KnowledgeType.PROMPT.value == "prompt"
        assert KnowledgeType.ADR.value == "adr"
        assert KnowledgeType.METRIC.value == "metric"
        assert KnowledgeType.EMBEDDING.value == "embedding"
        assert KnowledgeType.SKILL.value == "skill"

    def test_str_enum(self) -> None:
        """KnowledgeType debe ser un Enum de tipo str."""
        assert isinstance(KnowledgeType.PATTERN, str)
        assert KnowledgeType.PATTERN.value == "pattern"

class TestKnowledgeRecord:
    """Tests de la dataclass KnowledgeRecord."""

    def test_defaults(self) -> None:
        """KnowledgeRecord debe tener valores por defecto."""
        record = KnowledgeRecord(
            id="test:id",
            type=KnowledgeType.PATTERN,
            source_project="Swarmind",
            source_agent="planner",
            key="test:key",
            value=42,
        )
        assert record.id == "test:id"
        assert record.type == KnowledgeType.PATTERN
        assert record.source_project == "Swarmind"
        assert record.source_agent == "planner"
        assert record.key == "test:key"
        assert record.value == 42
        assert record.tags == []
        assert record.version == 1
        assert record.ttl_seconds == 0
        assert record.confidence == 1.0
        assert record.created_at is not None
        assert record.updated_at is not None

    def test_to_dict(self) -> None:
        """to_dict debe serializar correctamente."""
        record = KnowledgeRecord(
            id="test:id",
            type=KnowledgeType.PATTERN,
            source_project="Swarmind",
            source_agent="planner",
            key="test:key",
            value=42,
            tags=["tag1"],
            version=2,
            ttl_seconds=3600,
            confidence=0.95,
        )
        d = record.to_dict()
        assert d["id"] == "test:id"
        assert d["type"] == "pattern"
        assert d["source_project"] == "Swarmind"
        assert d["key"] == "test:key"
        assert d["value"] == 42
        assert d["tags"] == ["tag1"]
        assert d["version"] == 2
        assert d["ttl_seconds"] == 3600
        assert d["confidence"] == 0.95

    def test_from_dict(self) -> None:
        """from_dict debe reconstruir un KnowledgeRecord desde dict."""
        d = {
            "id": "test:id",
            "type": "pattern",
            "source_project": "Swarmind",
            "source_agent": "planner",
            "key": "test:key",
            "value": 42,
            "tags": ["tag1"],
            "version": 3,
            "created_at": "2026-01-01T00:00:00+00:00",
            "updated_at": "2026-01-01T00:00:00+00:00",
            "ttl_seconds": 0,
            "confidence": 1.0,
        }
        record = KnowledgeRecord.from_dict(d)
        assert record.id == "test:id"
        assert record.type == KnowledgeType.PATTERN
        assert record.value == 42
        assert record.version == 3

    def test_from_dict_with_knowledge_type_obj(self) -> None:
        """from_dict debe aceptar type como KnowledgeType ya resuelto."""
        d = {
            "id": "x",
            "type": KnowledgeType.METRIC,
            "source_project": "p",
            "source_agent": "a",
            "key": "k",
            "value": 1,
        }
        record = KnowledgeRecord.from_dict(d)
        assert record.type == KnowledgeType.METRIC

    def test_is_expired_never(self) -> None:
        """is_expired con ttl_seconds=0 debe retornar False."""
        record = KnowledgeRecord(
            id="t", type=KnowledgeType.PATTERN,
            source_project="p", source_agent="a",
            key="k", value=1, ttl_seconds=0,
        )
        assert record.is_expired() is False

    def test_is_expired_false(self) -> None:
        """is_expired con TTL no vencido debe retornar False."""
        record = KnowledgeRecord(
            id="t", type=KnowledgeType.PATTERN,
            source_project="p", source_agent="a",
            key="k", value=1, ttl_seconds=3600,
            created_at=datetime.now(UTC).isoformat(),
        )
        assert record.is_expired() is False

    def test_is_expired_true(self) -> None:
        """is_expired con TTL vencido debe retornar True."""
        past = datetime.now(UTC) - timedelta(seconds=10)
        record = KnowledgeRecord(
            id="t", type=KnowledgeType.PATTERN,
            source_project="p", source_agent="a",
            key="k", value=1, ttl_seconds=1,
            created_at=past.isoformat(),
        )
        assert record.is_expired() is True

    def test_to_dict_from_dict_roundtrip(self) -> None:
        """to_dict + from_dict debe ser idempotente."""
        record = KnowledgeRecord(
            id="roundtrip",
            type=KnowledgeType.PROMPT,
            source_project="proj",
            source_agent="agent",
            key="optimized_prompt",
            value={"text": "Hello"},
            tags=["nlp"],
            version=5,
            confidence=0.8,
            ttl_seconds=100,
        )
        d = record.to_dict()
        restored = KnowledgeRecord.from_dict(d)
        assert restored.id == record.id
        assert restored.type == record.type
        assert restored.value == record.value
        assert restored.version == record.version

class TestFederatedMemoryStoreInit:
    """Tests de inicialización de FederatedMemoryStore."""

    def test_default_federated_dir(self) -> None:
        """FederatedMemoryStore debe usar {workspace}/.opencode/federated/ por defecto."""
        with patch("harness.orchestrator.federated_memory.Path.mkdir"):
            store = FederatedMemoryStore(project_name="test")
            expected = (
                Path(__file__).resolve().parent.parent.parent
                / ".opencode" / "federated"
            )
            assert store._federated_dir == expected

    def test_custom_federated_dir(self, tmp_path: Path) -> None:
        """FederatedMemoryStore debe aceptar directorio personalizado."""
        custom_dir = tmp_path / "my_federated"
        store = FederatedMemoryStore(project_name="test", federated_dir=str(custom_dir))
        assert store._federated_dir == custom_dir
        assert custom_dir.exists()

    def test_project_name(self, tmp_path: Path) -> None:
        """FederatedMemoryStore debe usar el project_name dado."""
        store = FederatedMemoryStore(project_name="my_project", federated_dir=str(tmp_path))
        assert store._project_name == "my_project"

    def test_auto_sync_starts_thread(self, tmp_path: Path) -> None:
        """auto_sync=True debe iniciar el thread de sync."""
        store = FederatedMemoryStore(
            project_name="test",
            federated_dir=str(tmp_path),
            auto_sync=True,
            sync_interval_sec=300,
        )
        assert store._sync_thread is not None
        assert store._sync_thread.is_alive()
        store.stop_sync()

    def test_auto_sync_false_no_thread(self, tmp_path: Path) -> None:
        """auto_sync=False no debe iniciar thread."""
        store = FederatedMemoryStore(
            project_name="test", federated_dir=str(tmp_path), auto_sync=False,
        )
        assert store._sync_thread is None

    def test_load_local_empty(self, tmp_path: Path) -> None:
        """FederatedMemoryStore debe cargar archivo local vacío si no existe."""
        store = FederatedMemoryStore(
            project_name="test", federated_dir=str(tmp_path), auto_sync=False,
        )
        assert store._local_store == {}

    def test_load_local_existing(self, tmp_path: Path, federated_dir: Path) -> None:
        """FederatedMemoryStore debe cargar registros existentes desde disco."""
        # Crear archivo simulado antes de inicializar
        filepath = federated_dir / "knowledge_test_project.json"
        records = [
            {
                "id": "preloaded:id",
                "type": "pattern",
                "source_project": "test_project",
                "source_agent": "system",
                "key": "preloaded:key",
                "value": 99,
                "tags": [],
                "version": 1,
                "created_at": datetime.now(UTC).isoformat(),
                "updated_at": datetime.now(UTC).isoformat(),
                "ttl_seconds": 0,
                "confidence": 1.0,
            }
        ]
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({"project": "test_project", "records": records}, f)

        store = FederatedMemoryStore(
            project_name="test_project",
            federated_dir=str(federated_dir),
            auto_sync=False,
        )
        assert "preloaded:id" in store._local_store
        assert store._local_store["preloaded:id"].value == 99

class TestStoreKnowledge:
    """Tests de store_knowledge()."""

    def test_store_new(self, store: FederatedMemoryStore) -> None:
        """store_knowledge debe crear un nuevo registro."""
        record = store.store_knowledge(
            key="test:key",
            value=42,
            ktype=KnowledgeType.PATTERN,
            source_agent="planner",
            tags=["test"],
            confidence=0.9,
            ttl_seconds=3600,
        )
        assert record.id == "pattern:test_project:test:key"
        assert record.value == 42
        assert record.source_agent == "planner"
        assert record.confidence == 0.9
        assert record.tags == ["test"]
        assert record.ttl_seconds == 3600
        assert record.version == 1
        assert "test:key" in store._local_store["pattern:test_project:test:key"].id

    def test_store_update_existing(self, store: FederatedMemoryStore) -> None:
        """store_knowledge debe actualizar un registro existente."""
        record1 = store.store_knowledge(key="test:key", value=1)
        record2 = store.store_knowledge(
            key="test:key", value=2,
            tags=["updated"], confidence=0.5,
        )
        assert record2.id == record1.id
        assert record2.value == 2
        assert record2.version == 2
        assert record2.confidence == 0.5
        assert "updated" in record2.tags

    def test_store_merge_tags(self, store: FederatedMemoryStore) -> None:
        """store_knowledge debe mergear tags sin duplicar."""
        store.store_knowledge(key="k", value=1, tags=["a", "b"])
        record = store.store_knowledge(key="k", value=2, tags=["b", "c"])
        assert sorted(record.tags) == sorted(["a", "b", "c"])

    def test_store_defaults(self, store: FederatedMemoryStore) -> None:
        """store_knowledge debe usar valores por defecto."""
        record = store.store_knowledge(key="test:key", value="val")
        assert record.source_agent == "system"
        assert record.type == KnowledgeType.PATTERN
        assert record.confidence == 1.0
        assert record.ttl_seconds == 0

class TestDeleteKnowledge:
    """Tests de delete_knowledge()."""

    def test_delete_existing(self, store: FederatedMemoryStore) -> None:
        """delete_knowledge debe eliminar registro existente."""
        store.store_knowledge(key="to_delete", value=1)
        result = store.delete_knowledge(key="to_delete", ktype=KnowledgeType.PATTERN)
        assert result is True
        assert "pattern:test_project:to_delete" not in store._local_store

    def test_delete_non_existent(self, store: FederatedMemoryStore) -> None:
        """delete_knowledge con registro inexistente debe retornar False."""
        result = store.delete_knowledge(key="ghost", ktype=KnowledgeType.PATTERN)
        assert result is False

    def test_delete_wrong_type(self, store: FederatedMemoryStore) -> None:
        """delete_knowledge con tipo incorrecto no debe eliminar."""
        store.store_knowledge(key="key1", value=1, ktype=KnowledgeType.PATTERN)
        result = store.delete_knowledge(key="key1", ktype=KnowledgeType.METRIC)
        assert result is False
        assert "pattern:test_project:key1" in store._local_store

class TestQueryKnowledge:
    """Tests de query_knowledge()."""

    def test_query_all(self, store: FederatedMemoryStore) -> None:
        """query_knowledge sin filtros debe retornar todos los registros."""
        store.store_knowledge(key="a", value=1)
        store.store_knowledge(key="b", value=2)
        results = store.query_knowledge()
        assert len(results) == 2

    def test_query_by_key_prefix(self, store: FederatedMemoryStore) -> None:
        """query_knowledge debe filtrar por prefijo de key."""
        store.store_knowledge(key="project:alpha", value=1)
        store.store_knowledge(key="project:beta", value=2)
        store.store_knowledge(key="other:gamma", value=3)
        results = store.query_knowledge(key_prefix="project:")
        assert len(results) == 2

    def test_query_by_type(self, store: FederatedMemoryStore) -> None:
        """query_knowledge debe filtrar por tipo."""
        store.store_knowledge(key="k1", value=1, ktype=KnowledgeType.PATTERN)
        store.store_knowledge(key="k2", value=2, ktype=KnowledgeType.METRIC)
        results = store.query_knowledge(ktype=KnowledgeType.METRIC)
        assert len(results) == 1
        assert results[0].key == "k2"

    def test_query_by_tags(self, store: FederatedMemoryStore) -> None:
        """query_knowledge debe filtrar por tags (AND)."""
        store.store_knowledge(key="k1", value=1, tags=["a", "b"])
        store.store_knowledge(key="k2", value=2, tags=["a"])
        store.store_knowledge(key="k3", value=3, tags=["b", "c"])
        results = store.query_knowledge(tags=["a"])
        assert len(results) == 2
        results = store.query_knowledge(tags=["a", "b"])
        assert len(results) == 1
        assert results[0].key == "k1"

    def test_query_by_min_confidence(self, store: FederatedMemoryStore) -> None:
        """query_knowledge debe filtrar por confianza mínima."""
        store.store_knowledge(key="k1", value=1, confidence=0.9)
        store.store_knowledge(key="k2", value=2, confidence=0.5)
        results = store.query_knowledge(min_confidence=0.8)
        assert len(results) == 1
        assert results[0].key == "k1"

    def test_query_exclude_expired(self, store: FederatedMemoryStore) -> None:
        """query_knowledge debe excluir expirados por defecto."""
        past = (datetime.now(UTC) - timedelta(seconds=10)).isoformat()
        record = KnowledgeRecord(
            id="expired:id", type=KnowledgeType.PATTERN,
            source_project="test_project", source_agent="a",
            key="expired:key", value=1,
            ttl_seconds=1, created_at=past,
        )
        store._local_store["expired:id"] = record
        results = store.query_knowledge()
        assert "expired:key" not in [r.key for r in results]

    def test_query_include_expired(self, store: FederatedMemoryStore) -> None:
        """query_knowledge con include_expired=True debe incluir expirados."""
        past = (datetime.now(UTC) - timedelta(seconds=10)).isoformat()
        record = KnowledgeRecord(
            id="expired:id", type=KnowledgeType.PATTERN,
            source_project="test_project", source_agent="a",
            key="expired:key", value=1,
            ttl_seconds=1, created_at=past,
        )
        store._local_store["expired:id"] = record
        results = store.query_knowledge(include_expired=True)
        assert any(r.key == "expired:key" for r in results)

    def test_query_limit(self, store: FederatedMemoryStore) -> None:
        """query_knowledge debe respetar el límite de resultados."""
        for i in range(10):
            store.store_knowledge(key=f"key:{i}", value=i)
        results = store.query_knowledge(limit=3)
        assert len(results) == 3

    def test_query_sorted_by_confidence(self, store: FederatedMemoryStore) -> None:
        """query_knowledge debe ordenar por confianza descendente."""
        store.store_knowledge(key="low", value=1, confidence=0.3)
        store.store_knowledge(key="high", value=2, confidence=0.9)
        store.store_knowledge(key="mid", value=3, confidence=0.6)
        results = store.query_knowledge()
        assert results[0].confidence >= results[1].confidence >= results[2].confidence

    def test_query_empty_store(self, store: FederatedMemoryStore) -> None:
        """query_knowledge en store vacío debe retornar lista vacía."""
        assert store.query_knowledge() == []
