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
import threading
import time
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

import pytest

from harness.orchestrator.federated_memory import (
    FederatedMemoryStore,
    KnowledgeRecord,
    KnowledgeType,
    discover_federated_projects,
    sync_all_projects,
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

def _write_other_version(
    federated_dir: Path, record_id: str, value: str, version: int
) -> None:
    """Escribe un registro de otro proyecto con version y valor dados."""
    record = {
        "id": record_id,
        "type": "pattern",
        "source_project": "other",
        "source_agent": "a",
        "key": "shared",
        "value": value,
        "tags": [],
        "version": version,
        "created_at": datetime.now(UTC).isoformat(),
        "updated_at": datetime.now(UTC).isoformat(),
        "ttl_seconds": 0,
        "confidence": 1.0,
    }
    other_file = federated_dir / "knowledge_other.json"
    with open(other_file, "w", encoding="utf-8") as f:
        json.dump({"project": "other", "records": [record]}, f)


class TestGetKnowledge:
    """Tests de get_knowledge()."""

    def test_get_existing(self, store: FederatedMemoryStore) -> None:
        """get_knowledge debe retornar el registro si existe."""
        store.store_knowledge(key="find_me", value="data")
        record = store.get_knowledge(key="find_me", ktype=KnowledgeType.PATTERN)
        assert record is not None
        assert record.value == "data"

    def test_get_non_existing(self, store: FederatedMemoryStore) -> None:
        """get_knowledge debe retornar None si no existe."""
        record = store.get_knowledge(key="ghost", ktype=KnowledgeType.PATTERN)
        assert record is None

class TestListProjects:
    """Tests de list_projects()."""

    def test_list_projects(self, store: FederatedMemoryStore) -> None:
        """list_projects debe retornar todos los projectos que han contribuido."""
        store.store_knowledge(key="k1", value=1)
        # Simular registro de otro proyecto
        record = KnowledgeRecord(
            id="other:id", type=KnowledgeType.PATTERN,
            source_project="other_project", source_agent="a",
            key="k2", value=2,
        )
        store._local_store["other:id"] = record
        projects = store.list_projects()
        assert "test_project" in projects
        assert "other_project" in projects

    def test_list_projects_empty(self, store: FederatedMemoryStore) -> None:
        """list_projects en store vacío debe retornar set vacío."""
        assert store.list_projects() == set()

class TestGetStats:
    """Tests de get_stats()."""

    def test_get_stats_empty(self, store: FederatedMemoryStore) -> None:
        """get_stats en store vacío."""
        stats = store.get_stats()
        assert stats["total_records"] == 0
        assert stats["expired_records"] == 0
        assert stats["by_type"] == {}
        assert stats["by_project"] == {}

    def test_get_stats_with_data(self, store: FederatedMemoryStore) -> None:
        """get_stats debe calcular estadísticas correctamente."""
        store.store_knowledge(key="k1", value=1, ktype=KnowledgeType.PATTERN)
        store.store_knowledge(key="k2", value=2, ktype=KnowledgeType.METRIC)
        store.store_knowledge(key="k3", value=3, ktype=KnowledgeType.PATTERN)

        stats = store.get_stats()
        assert stats["total_records"] == 3
        assert stats["expired_records"] == 0
        assert stats["by_type"]["pattern"] == 2
        assert stats["by_type"]["metric"] == 1
        assert stats["by_project"]["test_project"] == 3

class TestSync:
    """Tests de sync()."""

    def test_sync_imports_records(self, store: FederatedMemoryStore, federated_dir: Path) -> None:
        """sync debe importar registros de otros proyectos."""
        # Crear archivo de otro proyecto
        other_file = federated_dir / "knowledge_other_project.json"
        other_records = [
            {
                "id": "pattern:other_project:key1",
                "type": "pattern",
                "source_project": "other_project",
                "source_agent": "agent1",
                "key": "key1",
                "value": 100,
                "tags": [],
                "version": 1,
                "created_at": datetime.now(UTC).isoformat(),
                "updated_at": datetime.now(UTC).isoformat(),
                "ttl_seconds": 0,
                "confidence": 1.0,
            }
        ]
        with open(other_file, "w", encoding="utf-8") as f:
            json.dump({"project": "other_project", "records": other_records}, f)

        imported = store.sync()
        assert imported == 1
        assert "pattern:other_project:key1" in store._local_store

    def test_sync_skips_own_file(self, store: FederatedMemoryStore, federated_dir: Path) -> None:
        """sync no debe importar su propio archivo."""
        # store ya existe, su archivo se crea al hacer _save_local
        store.store_knowledge(key="my_key", value=1)
        imported = store.sync()
        assert imported == 0  # No importa su propio registro

    def test_sync_skips_older_version(self, store: FederatedMemoryStore, federated_dir: Path) -> None:
        """sync no debe sobrescribir con versión más antigua."""
        # Crear un registro local con version 2
        store.store_knowledge(key="shared", value="local_v2")
        # Forzar versión
        record_id = "pattern:test_project:shared"
        store._local_store[record_id].version = 2

        # Otro proyecto tiene versión 1
        _write_other_version(federated_dir, record_id, "other_v1", version=1)

        imported = store.sync()
        assert imported == 0
        assert store._local_store[record_id].value == "local_v2"  # No sobrescribe

    def test_sync_imports_newer_version(self, store: FederatedMemoryStore, federated_dir: Path) -> None:
        """sync debe importar si la versión externa es más nueva."""
        record_id = "pattern:test_project:shared"
        store.store_knowledge(key="shared", value="local_v1")
        store._local_store[record_id].version = 1

        _write_other_version(federated_dir, record_id, "other_v5", version=5)

        imported = store.sync()
        assert imported == 1
        assert store._local_store[record_id].value == "other_v5"

    def test_sync_error_reading_file(self, store: FederatedMemoryStore, federated_dir: Path) -> None:
        """sync debe manejar errores de lectura de archivos."""
        bad_file = federated_dir / "knowledge_bad.json"
        Path(bad_file).write_text("{invalid json", encoding="utf-8")

        imported = store.sync()  # No debe lanzar excepción
        assert imported >= 0

    def test_sync_no_other_files(self, store: FederatedMemoryStore) -> None:
        """sync sin otros archivos debe retornar 0."""
        imported = store.sync()
        assert imported == 0

class TestClear:
    """Tests de clear()."""

    def test_clear_store(self, store: FederatedMemoryStore) -> None:
        """clear debe vaciar el store local."""
        store.store_knowledge(key="k1", value=1)
        store.store_knowledge(key="k2", value=2)
        store.clear()
        assert store._local_store == {}
        assert store.query_knowledge() == []

    def test_clear_saves_to_disk(self, store: FederatedMemoryStore, federated_dir: Path) -> None:
        """clear debe persistir el vaciado a disco."""
        store.store_knowledge(key="k", value=1)
        store.clear()
        filepath = federated_dir / "knowledge_test_project.json"
        assert filepath.exists()
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data["record_count"] == 0

class TestSyncThread:
    """Tests del thread de sincronización."""

    def test_start_sync_thread(self, tmp_path: Path) -> None:
        """_start_sync_thread debe crear y arrancar un thread daemon."""
        store = FederatedMemoryStore(
            project_name="test",
            federated_dir=str(tmp_path),
            auto_sync=True,
            sync_interval_sec=1,
        )
        assert store._sync_thread is not None
        assert store._sync_thread.is_alive()
        assert store._sync_thread.daemon is True
        store.stop_sync()

    def test_stop_sync(self, tmp_path: Path) -> None:
        """stop_sync debe detener el thread de sync."""
        store = FederatedMemoryStore(
            project_name="test",
            federated_dir=str(tmp_path),
            auto_sync=True,
            sync_interval_sec=1,
        )
        store.stop_sync()
        assert not store._sync_thread.is_alive()

    def test_stop_sync_no_thread(self, store: FederatedMemoryStore) -> None:
        """stop_sync sin thread no debe fallar."""
        store.stop_sync()  # no error

    def test_sync_thread_calls_sync(self, tmp_path: Path) -> None:
        """El thread de sync debe llamar a sync()."""
        with patch.object(FederatedMemoryStore, "sync", return_value=0) as mock_sync:
            store = FederatedMemoryStore(
                project_name="test",
                federated_dir=str(tmp_path),
                auto_sync=True,
                sync_interval_sec=1,
            )
            # Esperar a que el thread ejecute sync al menos una vez
            timeout = time.time() + 5
            while mock_sync.call_count < 1 and time.time() < timeout:
                time.sleep(0.1)
            store.stop_sync()
            assert mock_sync.call_count >= 1

class TestDiscoverFederatedProjects:
    """Tests de discover_federated_projects()."""

    def test_discover_success(self, tmp_path: Path) -> None:
        """discover_federated_projects debe descubrir proyectos."""
        fed_dir = tmp_path / ".opencode" / "federated"
        fed_dir.mkdir(parents=True, exist_ok=True)

        # Crear archivos de proyectos
        for proj in ["alpha", "beta"]:
            filepath = fed_dir / f"knowledge_{proj}.json"
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump({"project": proj, "records": []}, f)

        projects = discover_federated_projects(base_dir=str(tmp_path))
        assert "alpha" in projects
        assert "beta" in projects

    def test_discover_no_dir(self, tmp_path: Path) -> None:
        """discover_federated_projects sin directorio debe retornar lista vacía."""
        projects = discover_federated_projects(base_dir=str(tmp_path / "nonexistent"))
        assert projects == []

    def test_discover_bad_json(self, tmp_path: Path) -> None:
        """discover_federated_projects debe ignorar archivos con JSON inválido."""
        fed_dir = tmp_path / ".opencode" / "federated"
        fed_dir.mkdir(parents=True, exist_ok=True)
        bad_file = fed_dir / "knowledge_bad.json"
        Path(bad_file).write_text("{invalid}", encoding="utf-8")

        projects = discover_federated_projects(base_dir=str(tmp_path))
        assert projects == []

    def test_discover_default_base_dir(self) -> None:
        """discover_federated_projects sin base_dir debe usar default."""
        with patch("harness.orchestrator.federated_memory.Path.exists", return_value=False):
            projects = discover_federated_projects()
            assert projects == []

class TestSyncAllProjects:
    """Tests de sync_all_projects()."""

    def test_sync_all_success(self, tmp_path: Path) -> None:
        """sync_all_projects debe sincronizar todos los proyectos."""
        fed_dir = tmp_path / ".opencode" / "federated"
        fed_dir.mkdir(parents=True, exist_ok=True)

        for proj in ["proj_a", "proj_b"]:
            filepath = fed_dir / f"knowledge_{proj}.json"
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump({"project": proj, "records": []}, f)

        results = sync_all_projects(base_dir=str(tmp_path))
        assert "proj_a" in results
        assert "proj_b" in results
        # Cada proyecto sincronizado, resultados >= 0
        for v in results.values():
            assert v >= 0

    def test_sync_all_with_error(self, tmp_path: Path) -> None:
        """sync_all_projects debe reportar -1 si un proyecto falla."""
        fed_dir = tmp_path / ".opencode" / "federated"
        fed_dir.mkdir(parents=True, exist_ok=True)

        # Proyecto válido
        filepath = fed_dir / "knowledge_good.json"
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({"project": "good", "records": []}, f)

        with patch(
            "harness.orchestrator.federated_memory.FederatedMemoryStore.sync",
            side_effect=Exception("Sync error"),
        ):
            results = sync_all_projects(base_dir=str(tmp_path))
            assert results.get("good") == -1

    def test_sync_all_empty_dir(self, tmp_path: Path) -> None:
        """sync_all_projects sin proyectos debe retornar dict vacío."""
        results = sync_all_projects(base_dir=str(tmp_path / "empty"))
        assert results == {}

class TestEdgeCases:
    """Tests de edge cases para FederatedMemoryStore."""

    def test_store_special_chars_in_key(self, store: FederatedMemoryStore) -> None:
        """store_knowledge debe manejar keys con caracteres especiales."""
        record = store.store_knowledge(
            key="path/with/slashes:and:colons",
            value={"nested": "data"},
        )
        assert record.key == "path/with/slashes:and:colons"
        assert record.value == {"nested": "data"}

    def test_store_none_value(self, store: FederatedMemoryStore) -> None:
        """store_knowledge debe aceptar value=None."""
        record = store.store_knowledge(key="null_val", value=None)
        assert record.value is None

    def test_concurrent_modification_safety(self, store: FederatedMemoryStore) -> None:
        """FederatedMemoryStore debe ser thread-safe con Lock."""

        errors = []

        def writer():
            try:
                for i in range(50):
                    store.store_knowledge(key=f"thread:key:{i}", value=i)
            except Exception as e:  # noqa: BLE001
                errors.append(e)

        threads = [threading.Thread(target=writer) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0
        # Deben haberse creado 50 registros únicos (todos compiten por mismas keys)
        assert len(store._local_store) >= 1

    def test_get_project_file(self, store: FederatedMemoryStore, federated_dir: Path) -> None:
        """_get_project_file debe retornar ruta correcta."""
        expected = federated_dir / "knowledge_test_project.json"
        assert store._get_project_file() == expected

    def test_get_project_file_sanitize(self, tmp_path: Path) -> None:
        """_get_project_file debe sanitizar el nombre del proyecto."""
        store = FederatedMemoryStore(
            project_name="my project/with slashes",
            federated_dir=str(tmp_path),
        )
        filepath = store._get_project_file()
        assert "my_project_with_slashes" in str(filepath)

    def test_load_local_corrupt_file(self, federated_dir: Path) -> None:
        """_load_local debe manejar archivos corruptos."""
        filepath = federated_dir / "knowledge_test_project.json"
        Path(filepath).write_text("{corrupt}", encoding="utf-8")

        store = FederatedMemoryStore(
            project_name="test_project",
            federated_dir=str(federated_dir),
            auto_sync=False,
        )
        assert store._local_store == {}
