"""Tests del endurecimiento del runtime de memoria (spec memory-runtime-hardening).

Cubre cuatro superficies del ciclo FR-0010 (2026-11-30):

  1. Resolución de la memoria central (`.swarmind_config.json` → RuscaDB) sin
     depender de variables de entorno.
  2. Cifrado nativo aplicable: `open_encrypted_store` con estado completo.
  3. Write gate opt-in (OWASP ASI06): esquemas declarativos, cuarentena y
     pass-through para colecciones no gobernadas.
  4. Validación de versión repo ↔ instalación global (`version_parity`) y
     `--dry-run` del health-check.

Los tests de cifrado se saltan si la DLL de RuscaDB no está disponible.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.memory_rag.memory_config import MemoryConfig
from harness.memory_rag.memory_guard import MemoryGuard, guard_from_env, load_schemas

ROOT = Path(__file__).resolve().parents[2]
VERIFY_CLI = ROOT / "scripts" / "verify_swarmind_setup.py"

try:
    from harness.memory_rag.ruscadb import RuscadbError, load_library

    load_library()
    _RUSCADB_AVAILABLE = True
except Exception:  # noqa: BLE001
    _RUSCADB_AVAILABLE = False

#: Schema declarativo (nombres de tipo, tal como viajan en el JSON).
SCHEMA = {"id": "str", "agent": "str", "content": "str", "timestamp": "str"}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _central_memory(tmp_path: Path, *, with_rusca_path: bool = True) -> Path:
    """Crea una memoria central fake con su `.swarmind_config.json`.

    Args:
        tmp_path: Directorio temporal del test.
        with_rusca_path: Si True incluye `ruscadb_path` en el config.

    Returns:
        Ruta de la raíz de memoria central.
    """
    home = tmp_path / "home"
    root = home / "Documents" / "Memory_Proyects"
    (root / "data").mkdir(parents=True)
    data = {"memory_root": str(root)}
    if with_rusca_path:
        data["ruscadb_path"] = str(root / "data" / "ruscadb.db")
    (root / ".swarmind_config.json").write_text(json.dumps(data), encoding="utf-8")
    return root


def _patch_home(monkeypatch: pytest.MonkeyPatch, home: Path) -> None:
    """Redirige `Path.home()` al hogar temporal del test."""
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))


def _load_verify_module():
    """Importa `scripts/verify_swarmind_setup.py` como módulo aislado."""
    spec = importlib.util.spec_from_file_location("verify_setup_under_test", VERIFY_CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# AC-MR1..MR3 — resolución de la memoria central
# ---------------------------------------------------------------------------


def test_resolves_ruscadb_path_from_config_without_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR1: sin env, el `ruscadb_path` del config es la ruta efectiva."""
    root = _central_memory(tmp_path)
    _patch_home(monkeypatch, tmp_path / "home")
    monkeypatch.delenv("MEMORY_ROOT", raising=False)
    monkeypatch.delenv("RUSCADB_PATH", raising=False)

    config = MemoryConfig()

    assert Path(config.ruscadb_path) == root / "data" / "ruscadb.db"


def test_falls_back_to_memory_root_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR2: sin `ruscadb_path` en el config, se usa `<root>/data/ruscadb.db`."""
    root = _central_memory(tmp_path, with_rusca_path=False)
    _patch_home(monkeypatch, tmp_path / "home")
    monkeypatch.delenv("MEMORY_ROOT", raising=False)
    monkeypatch.delenv("RUSCADB_PATH", raising=False)

    assert Path(MemoryConfig().ruscadb_path) == root / "data" / "ruscadb.db"


def test_without_config_keeps_legacy_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR2: sin config ni env, la ruta queda vacía (legacy del store)."""
    _patch_home(monkeypatch, tmp_path / "home")
    (tmp_path / "home" / "Documents").mkdir(parents=True)
    monkeypatch.delenv("MEMORY_ROOT", raising=False)
    monkeypatch.delenv("RUSCADB_PATH", raising=False)

    assert MemoryConfig().ruscadb_path == ""


def test_explicit_path_wins_over_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR3: el valor explícito del constructor gana al config."""
    _central_memory(tmp_path)
    _patch_home(monkeypatch, tmp_path / "home")
    monkeypatch.delenv("MEMORY_ROOT", raising=False)
    explicit = tmp_path / "otra" / "db.db"

    assert MemoryConfig(ruscadb_path=str(explicit)).ruscadb_path == str(explicit)


@given(st.text(min_size=1, max_size=60).filter(lambda s: "\x00" not in s))
def test_p2_explicit_path_is_stable(explicit: str) -> None:
    """P2: con valor explícito la ruta resultante es exactamente ese valor."""
    assert MemoryConfig(ruscadb_path=explicit).ruscadb_path == explicit


def test_resolution_is_idempotent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """P1: resolver dos veces devuelve la misma ruta."""
    _central_memory(tmp_path)
    _patch_home(monkeypatch, tmp_path / "home")
    monkeypatch.delenv("MEMORY_ROOT", raising=False)
    monkeypatch.delenv("RUSCADB_PATH", raising=False)

    first = MemoryConfig().ruscadb_path
    second = MemoryConfig().ruscadb_path

    assert first == second
    assert first


@pytest.mark.skipif(not _RUSCADB_AVAILABLE, reason="RuscaDB C-ABI no disponible")
def test_knn_search_with_real_float32_embedding(tmp_path: Path) -> None:
    """AC-MR9: un embedding float32 normalizado (con exponentes) se busca bien.

    Bug 2026-11-30: `json.dumps` emitia ``1e-05`` y el parser RQL rechazaba el
    vector; `search` degradaba a ``[]`` en silencio.
    """
    import numpy as np

    from harness.memory_rag.ruscadb_store import RuscaDBStore

    rng = np.random.default_rng(7)
    vectors = rng.standard_normal((5, 384)).astype(np.float32)
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    assert any("e-" in repr(float(v)) or "e+" in repr(float(v)) for v in vectors.ravel())

    store = RuscaDBStore(db_path=str(tmp_path / "knn.db"))
    try:
        store.insert("emb", vectors, [{"k": i} for i in range(5)])
        hits = store.search("emb", vectors[2], top_k=1)
    finally:
        store.close()

    assert hits
    assert hits[0]["metadata"]["k"] == 2


# ---------------------------------------------------------------------------
# AC-MR4 — cifrado nativo
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not _RUSCADB_AVAILABLE, reason="RuscaDB C-ABI no disponible")
def test_encrypted_store_roundtrip(tmp_path: Path) -> None:
    """AC-MR4: el store cifrado abre, escribe y busca."""
    from harness.memory_rag.ruscadb_store import RuscaDBStore

    store = RuscaDBStore.open_encrypted_store(str(tmp_path / "enc.db"), "passphrase-correcta")
    try:
        store.insert("enc", [[1.0, 0.0]], [{"Text": "hola cifrado"}])
        hits = store.search("enc", [1.0, 0.0], top_k=1)
    finally:
        store.close()

    assert hits
    assert hits[0]["metadata"]["Text"] == "hola cifrado"


@pytest.mark.skipif(not _RUSCADB_AVAILABLE, reason="RuscaDB C-ABI no disponible")
def test_encrypted_store_rejects_wrong_passphrase(tmp_path: Path) -> None:
    """AC-MR4: una passphrase incorrecta falla con RuscadbError."""
    from harness.memory_rag.ruscadb_store import RuscaDBStore

    path = str(tmp_path / "enc.db")
    store = RuscaDBStore.open_encrypted_store(path, "passphrase-correcta")
    store.close()

    with pytest.raises(RuscadbError):
        RuscaDBStore.open_encrypted_store(path, "passphrase-incorrecta")


# ---------------------------------------------------------------------------
# AC-MR5..MR7 — write gate opt-in (OWASP ASI06)
# ---------------------------------------------------------------------------


def test_guard_from_env_activo_por_defecto(monkeypatch: pytest.MonkeyPatch) -> None:
    """Sin env el guard esta activo y es pass-through sin schemas."""
    monkeypatch.delenv("SWARMIND_MEMORY_GUARD", raising=False)
    monkeypatch.delenv("SWARMIND_MEMORY_SCHEMAS", raising=False)

    guard = guard_from_env()

    assert guard is not None
    assert guard.validate("desconocida", {"cualquier": "cosa"}) == []


def test_guard_from_env_se_desactiva_con_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """SWARMIND_MEMORY_GUARD=0 permite apagar el guard explicitamente."""
    monkeypatch.setenv("SWARMIND_MEMORY_GUARD", "0")

    assert guard_from_env() is None


def test_guard_from_env_loads_schemas(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR5: con env y JSON válido, el guard valida la colección registrada."""
    schemas = tmp_path / "schemas.json"
    schemas.write_text(
        json.dumps({"mem": {"id": "str", "agent": "str", "content": "str"}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("SWARMIND_MEMORY_GUARD", "1")
    monkeypatch.setenv("SWARMIND_MEMORY_SCHEMAS", str(schemas))

    guard = guard_from_env()

    assert guard is not None
    ok = {"id": "1", "agent": "cli", "content": "hola"}
    assert guard.validate("mem", ok) == []
    assert guard.validate("mem", {**ok, "extra": "x"})


def test_guard_passthrough_for_unknown_collection() -> None:
    """AC-MR6/P3: colección sin esquema → el record vuelve sin cambios."""
    guard = MemoryGuard({}, allow_unknown=True)
    record = {"Text": "x", "extra": 1}

    assert guard.guard_write("desconocida", record) == record
    assert guard.validate("desconocida", {"cualquier": "cosa"}) == []


def test_load_schemas_rejects_invalid_json(tmp_path: Path) -> None:
    """AC-MR7: JSON inválido → ValueError con WHAT/WHY/WHERE."""
    bad = tmp_path / "bad.json"
    bad.write_text("{no es json", encoding="utf-8")

    with pytest.raises(ValueError) as excinfo:
        load_schemas(bad)

    assert "WHAT:" in str(excinfo.value)


def test_load_schemas_rejects_unknown_type(tmp_path: Path) -> None:
    """AC-MR7: tipo desconocido en el schema → ValueError legible."""
    bad = tmp_path / "types.json"
    bad.write_text(json.dumps({"mem": {"id": "uuid"}}), encoding="utf-8")

    with pytest.raises(ValueError) as excinfo:
        load_schemas(bad)

    assert "WHAT:" in str(excinfo.value)


@pytest.mark.skipif(not _RUSCADB_AVAILABLE, reason="RuscaDB C-ABI no disponible")
def test_store_defaults_mantenimiento_seguro(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Guard, heat y reconciliacion activos por defecto sin romper writes."""
    from harness.memory_rag.ruscadb_store import RuscaDBStore

    for var in ("SWARMIND_MEMORY_GUARD", "SWARMIND_MEMORY_HEAT", "SWARMIND_RECONCILE_EVERY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.delenv("SWARMIND_MEMORY_SCHEMAS", raising=False)
    store = RuscaDBStore(db_path=str(tmp_path / "defaults.db"))
    try:
        assert store._memory_guard is not None
        assert store._heat_policy is not None
        assert store._reconcile_every > 0
        store.insert("mem", [[1.0, 0.0]], [{"trust_tier": "user_stated"}], texts=["hola"])
        hits = store.search("mem", [1.0, 0.0], top_k=1)
    finally:
        store.close()
    assert hits and hits[0]["text"] == "hola"


@pytest.mark.skipif(not _RUSCADB_AVAILABLE, reason="RuscaDB C-ABI no disponible")
def test_store_permite_desactivar_mantenimiento_por_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Variables en 0 restauran el modo manual/opt-in."""
    from harness.memory_rag.ruscadb_store import RuscaDBStore

    monkeypatch.setenv("SWARMIND_MEMORY_GUARD", "0")
    monkeypatch.setenv("SWARMIND_MEMORY_HEAT", "0")
    monkeypatch.setenv("SWARMIND_RECONCILE_EVERY", "0")
    store = RuscaDBStore(db_path=str(tmp_path / "off.db"))
    try:
        assert store._memory_guard is None
        assert store._heat_policy is None
        assert store._reconcile_every == 0
    finally:
        store.close()


@pytest.mark.skipif(not _RUSCADB_AVAILABLE, reason="RuscaDB C-ABI no disponible")
def test_store_injects_guard_and_quarantines(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR5: el store inyecta el guard y marca en cuarentena el write inválido."""
    from harness.memory_rag.ruscadb_store import RuscaDBStore

    schemas = tmp_path / "schemas.json"
    schemas.write_text(json.dumps({"mem": SCHEMA}), encoding="utf-8")
    monkeypatch.setenv("SWARMIND_MEMORY_GUARD", "1")
    monkeypatch.setenv("SWARMIND_MEMORY_SCHEMAS", str(schemas))
    monkeypatch.delenv("SWARMIND_MEMORY_GUARD_STRICT", raising=False)

    store = RuscaDBStore(db_path=str(tmp_path / "guard.db"))
    try:
        store.insert("mem", [[1.0, 0.0]], [{"Text": "sin schema"}])
        raw = store.execute("SELECT id, trust_tier FROM mem")
        hits = store.search("mem", [1.0, 0.0], top_k=1)
    finally:
        store.close()

    rows = json.loads(raw)
    assert rows
    assert rows[0]["trust_tier"]["Text"] == "quarantined"
    # Invariante de seguridad: una entrada en cuarentena no se sirve por defecto.
    assert hits == []


@pytest.mark.skipif(not _RUSCADB_AVAILABLE, reason="RuscaDB C-ABI no disponible")
def test_store_strict_guard_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR5: en modo estricto el write inválido bloquea con WHAT/WHY/WHERE."""
    from harness.memory_rag.ruscadb_store import RuscaDBStore

    schemas = tmp_path / "schemas.json"
    schemas.write_text(json.dumps({"mem": SCHEMA}), encoding="utf-8")
    monkeypatch.setenv("SWARMIND_MEMORY_GUARD", "1")
    monkeypatch.setenv("SWARMIND_MEMORY_SCHEMAS", str(schemas))
    monkeypatch.setenv("SWARMIND_MEMORY_GUARD_STRICT", "1")

    store = RuscaDBStore(db_path=str(tmp_path / "strict.db"))
    try:
        with pytest.raises(ValueError, match="WHAT=write_bloqueado"):
            store.insert("mem", [[1.0, 0.0]], [{"Text": "sin schema"}])
    finally:
        store.close()


# ---------------------------------------------------------------------------
# AC-MR8 — paridad de versión y --dry-run
# ---------------------------------------------------------------------------


def _write_repo(tmp_path: Path, version: str) -> Path:
    """Crea un repo mínimo con `pyproject.toml`."""
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        f'[project]\nname = "swarmind-harness"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    return repo


def _write_stamp(tmp_path: Path, version: str) -> Path:
    """Crea una instalación global mínima con sello de versión."""
    global_dir = tmp_path / "global"
    (global_dir / ".swarmind").mkdir(parents=True)
    (global_dir / ".swarmind" / "install.json").write_text(
        json.dumps({"stamp_version": 1, "version": version}), encoding="utf-8"
    )
    return global_dir


def test_version_parity_ok(tmp_path: Path) -> None:
    """AC-MR8: repo y sello con la misma versión → OK."""
    module = _load_verify_module()
    repo = _write_repo(tmp_path, "11.101.0")
    global_dir = _write_stamp(tmp_path, "11.101.0")

    result = module.check_version_parity(repo, global_dir)

    assert result["ok"] is True


def test_version_parity_mismatch(tmp_path: Path) -> None:
    """AC-MR8: versiones distintas → FAIL con detalle."""
    module = _load_verify_module()
    repo = _write_repo(tmp_path, "11.101.0")
    global_dir = _write_stamp(tmp_path, "11.100.0")

    result = module.check_version_parity(repo, global_dir)

    assert result["ok"] is False
    assert "11.101.0" in result["why"]
    assert "11.100.0" in result["why"]


def test_version_parity_skips_without_repo(tmp_path: Path) -> None:
    """AC-MR8: sin repo (instalación sola) no bloquea."""
    module = _load_verify_module()
    global_dir = _write_stamp(tmp_path, "11.101.0")

    result = module.check_version_parity(tmp_path / "sin-repo", global_dir)

    assert result["ok"] is True
    assert result["fatal"] is False


def test_cli_accepts_dry_run_without_writing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AC-MR8: `--dry-run --fix` se acepta y no crea nada."""
    module = _load_verify_module()
    memory_root = tmp_path / "memoria"
    (memory_root / "data").mkdir(parents=True)
    monkeypatch.setattr(module, "_MEMORY_ROOT", memory_root)
    monkeypatch.setattr(module, "_GLOBAL_DIR", tmp_path / "global")
    monkeypatch.setattr(sys, "argv", ["verify_swarmind_setup.py", "--dry-run", "--fix", "--quiet"])

    with pytest.raises(SystemExit) as excinfo:
        module.main()

    assert excinfo.value.code in (0, 1)
    assert not (memory_root / "data" / "knowledge").exists()
