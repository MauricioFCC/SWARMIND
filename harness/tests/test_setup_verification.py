"""Tests TDD: verificacion de setup Swarmind (fix ADR-0042).

Cubre las 3 correcciones del ADR-0042 (Causas 1 y 2):
  1. ``sync_opencode_global.py`` empaqueta el harness global COMPLETO
     (``__init__.py``, ``__main__.py``, ``vulture_whitelist.py``) para que
     ``import harness`` / ``python -m harness`` funcionen desde el global.
  2. ``ensure_memory_structure`` crea la memoria central (``Memory_Proyects``)
     con estructura LanceDB completa si NO existe (idempotente, no destructivo).
  3. ``verify_swarmind_setup.py`` health-check funcional: detecta harness
     global incompleto y memoria central ausente (WHAT+WHY+WHERE).

Basado en el estandar 2026 de empaquetado de agent skills (addyosmani/
agent-skills, Agent Plugins): skills + evals + hooks portables en una sola
ubicacion global re-instalable en cualquier PC nuevo.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
SCRIPTS_DIR = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import setup_memory_central
import sync_opencode_global
import verify_swarmind_setup


def _capture_system(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Mockea subprocess.run para capturar setx sin tocar el entorno real.

    Args:
        monkeypatch: Fixture de monkeypatch de pytest.

    Returns:
        Lista de comandos capturados (join de argv; vacia si no se llamo run).
    """
    calls: list[str] = []

    def fake_run(args, *a, **k):
        calls.append(" ".join(str(x) for x in args))
        return subprocess.CompletedProcess(args, 0)

    monkeypatch.setattr(verify_swarmind_setup.subprocess, "run", fake_run)
    return calls


def _clear_real_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Limpia env vars reales persistidas (setx ADR-0042) para tests herméticos.

    Los tests de persistencia deben ser independientes del entorno de la
    máquina: si DEV_SPACE_ROOT/MEMORY_ROOT ya están en el entorno real
    (persistidos por setx), persist_env_vars() correctamente NO los vuelve
    a setear (idempotencia), y el assert del test fallaría.

    Args:
        monkeypatch: Fixture de monkeypatch de pytest.
    """
    for var in ("DEV_SPACE_ROOT", "MEMORY_ROOT"):
        monkeypatch.delenv(var, raising=False)


# ---------------------------------------------------------------------------
# 1. Harness global empaquetado completo (Causa 2 ADR-0042)
# ---------------------------------------------------------------------------


def test_harness_files_incluyen_archivos_de_paquete() -> None:
    """El global debe incluir __init__.py y __main__.py (paquete importable)."""
    files = sync_opencode_global._HARNESS_FILES
    assert "__init__.py" in files, "Falta __init__.py: import harness falla"
    assert "__main__.py" in files, "Falta __main__.py: python -m harness falla"
    assert "vulture_whitelist.py" in files, "Falta vulture_whitelist.py en el motor"


def test_harness_files_corresponden_a_archivos_reales() -> None:
    """Cada entrada de _HARNESS_FILES debe existir en harness/ (sin entradas muertas).

    Acepta archivos y paquetes (directorios con __init__.py): los modulos
    refactorizados a paquete (scheduler/, run_commands/, etc.) son directorios.
    """
    src = ROOT / "harness"
    for fname in sync_opencode_global._HARNESS_FILES:
        path = src / fname
        is_pkg_dir = path.is_dir() and (path / "__init__.py").is_file()
        assert path.is_file() or is_pkg_dir, f"Entrada muerta en _HARNESS_FILES: {fname}"


def test_harness_include_cubre_context_evals_validation() -> None:
    """Regresion ADR-0042: el global debe incluir context, evals y validation.

    Estos subpaquetes del motor se sincronizan via ``_HARNESS_INCLUDE``; si se
    omiten, el harness global queda incompleto y los validadores/evals fallan.
    """
    include = sync_opencode_global._HARNESS_INCLUDE
    for required in ("validation", "context", "evals"):
        assert required in include, f"Falta '{required}' en _HARNESS_INCLUDE"


def test_harness_include_cubre_self_update_y_failure_registry() -> None:
    """Regresion 11.21: self_update, failure_registry y alpha_mining al global.

    ``self_update`` es el motor de auto-actualizacion (ciclo 11.21).
    ``failure_registry`` lo importa ``evolve_loop/failure_distiller.py`` (ya
    propagado): omitirlo deja un ImportError en runtime del harness global.
    ``alpha_mining`` lo referencian 3 skills del cerebro (contrato SSOT).
    """
    include = sync_opencode_global._HARNESS_INCLUDE
    for required in ("self_update", "failure_registry", "alpha_mining"):
        assert required in include, f"Falta '{required}' en _HARNESS_INCLUDE"


def _dependencias_no_propagadas(src: Path) -> set[str]:
    """Paquetes referenciados por codigo propagado que no viajan al global."""
    propagados = set(sync_opencode_global._HARNESS_INCLUDE)
    for entry in sync_opencode_global._HARNESS_FILES:
        if (src / entry).is_dir():
            propagados.add(entry)
    fuentes: list[Path] = [p for p in src.glob("*.py") if p.is_file()]
    for pkg in propagados:
        fuentes.extend(p for p in (src / pkg).rglob("*.py") if p.is_file())
    patron = re.compile(r"harness\.([a-z_][a-z0-9_]*)")
    rotos: set[str] = set()
    for archivo in fuentes:
        texto = archivo.read_text(encoding="utf-8", errors="ignore")
        for nombre in patron.findall(texto):
            es_paquete = (src / nombre).is_dir() and (src / nombre / "__init__.py").is_file()
            if es_paquete and nombre not in propagados:
                rotos.add(nombre)
    return rotos


def test_harness_include_sin_drift_de_dependencias() -> None:
    """Ningun paquete del motor importado por codigo propagado queda fuera.

    Contrato auto-detectable (no lista hardcodeada): escanea el codigo que SÍ
    viaja al global (archivos raiz + ``_HARNESS_INCLUDE`` + paquetes de
    ``_HARNESS_FILES``) y exige que toda referencia ``harness.<paquete>``
    apunte a un paquete tambien propagado. Sin esto, el harness global lanza
    ImportError en runtime por dependencias fantasma (drift silencioso).
    """
    rotos = _dependencias_no_propagadas(ROOT / "harness")
    assert not rotos, (
        "Dependencias del motor NO propagadas al global (drift): "
        f"{sorted(rotos)}. Anadelas a _HARNESS_INCLUDE o excluya el importador."
    )


# ---------------------------------------------------------------------------
# 2. Memoria central automatica con estructura LanceDB (Causa 1 ADR-0042)
# ---------------------------------------------------------------------------


def test_ensure_memory_structure_crea_estructura_completa(tmp_path: Path) -> None:
    """Crea toda la estructura de memoria central si no existe."""
    result = setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    for rel in setup_memory_central._MEMORY_DIRS:
        assert (tmp_path / rel).is_dir(), f"Falta directorio de memoria: {rel}"
    assert result["created"] >= 1
    assert result["root"] == tmp_path


def test_ensure_memory_structure_no_crea_dirs_planned_unused(tmp_path: Path) -> None:
    """No recrea carpetas planned-but-unused (evita que 'reaparezcan' al borrarlas)."""
    setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    for rel in ("syntheses", "personal", "projects", "inbox", "exports"):
        assert not (tmp_path / rel).exists(), f"No debe recrear {rel} (unused)"


def test_ensure_memory_structure_idempotente(tmp_path: Path) -> None:
    """Segunda llamada no crea nada nuevo (no destructivo, preserva db)."""
    setup_memory_central.ensure_memory_structure(memory_root=tmp_path)
    # Simular db existente que NO debe borrarse
    (tmp_path / "data" / "lancedb" / "rag_chunks.lance").mkdir(parents=True)
    (tmp_path / "data" / "lancedb" / "rag_chunks.lance" / "data").mkdir(parents=True)

    result = setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    assert result["created"] == 0, "No debe recrear directorios existentes"
    assert (tmp_path / "data" / "lancedb" / "rag_chunks.lance").is_dir(), "No debe borrar db"


def test_ensure_memory_structure_crea_lancedb_y_config(tmp_path: Path) -> None:
    """Crea data/lancedb (con .gitkeep) y .swarmind_config.json."""
    setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    lancedb = tmp_path / "data" / "lancedb"
    assert lancedb.is_dir()
    assert (lancedb / ".gitkeep").exists() or any(lancedb.iterdir())

    config = tmp_path / ".swarmind_config.json"
    if config.exists():
        import json

        payload = json.loads(config.read_text(encoding="utf-8"))
        assert payload.get("memory_root"), "Config sin memory_root"


def test_ensure_memory_structure_inicializa_ruscadb(tmp_path: Path) -> None:
    """Una instalacion nueva queda con RuscaDB nativo y config apuntandole.

    Contrato: ``ensure_memory_structure`` no solo crea directorios LanceDB
    (legado) sino que inicializa las colecciones canonicas del backend nativo
    y deja ``vector_backend: ruscadb`` en la config.
    """
    import json

    result = setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    rusca = tmp_path / "data" / "ruscadb.db"
    assert rusca.is_file(), "No se creo el RuscaDB central"
    assert result["ruscadb"]["ok"] is True
    assert result["ruscadb"]["collections"] >= len(
        setup_memory_central._CANONICAL_COLLECTIONS
    )

    payload = json.loads((tmp_path / ".swarmind_config.json").read_text(encoding="utf-8"))
    assert payload["vector_backend"] == "ruscadb"
    assert payload["ruscadb_path"]


def test_ensure_config_no_pisa_valores_existentes(tmp_path: Path) -> None:
    """La config existente del usuario se preserva (solo rellena ausentes)."""
    import json

    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / ".swarmind_config.json").write_text(
        json.dumps({"memory_root": "C:/personalizado", "backup_keep": 9}),
        encoding="utf-8",
    )

    setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    payload = json.loads((tmp_path / ".swarmind_config.json").read_text(encoding="utf-8"))
    assert payload["memory_root"] == "C:/personalizado", "Piso la raiz del usuario"
    assert payload["backup_keep"] == 9, "Perdio claves ajenas a la memoria"
    assert payload["vector_backend"] == "ruscadb"


# ---------------------------------------------------------------------------
# 3. verify_swarmind_setup.py health-check (WHAT+WHY+WHERE)
# ---------------------------------------------------------------------------


def test_verify_detecta_harness_global_incompleto(tmp_path: Path) -> None:
    """Health-check falla cuando el harness global no es paquete importable."""
    results = verify_swarmind_setup.run_checks(global_dir=tmp_path)

    assert "harness_global" in results
    assert results["harness_global"]["ok"] is False
    assert "why" in results["harness_global"], "Falta causa (WHY)"
    assert "where" in results["harness_global"], "Falta ubicacion (WHERE)"


def test_verify_detecta_memoria_central_ausente(tmp_path: Path) -> None:
    """Health-check falla cuando Memory_Proyects no existe."""
    results = verify_swarmind_setup.run_checks(
        global_dir=tmp_path, memory_root=tmp_path / "no_existe"
    )

    assert "memory_central" in results
    assert results["memory_central"]["ok"] is False
    assert "why" in results["memory_central"]


def test_verify_harness_ok_cuando_global_es_paquete(tmp_path: Path) -> None:
    """Health-check pasa cuando el global tiene __init__.py y __main__.py."""
    harness_dir = tmp_path / "harness"
    harness_dir.mkdir(parents=True)
    (harness_dir / "__init__.py").write_text("", encoding="utf-8")
    (harness_dir / "__main__.py").write_text("", encoding="utf-8")

    results = verify_swarmind_setup.run_checks(global_dir=tmp_path)
    assert results["harness_global"]["ok"] is True


def test_verify_lance_legado_no_basta(tmp_path: Path) -> None:
    """Un directorio LanceDB legacy ya no cuenta como memoria central."""
    lancedb = tmp_path / "data" / "lancedb"
    (lancedb / "rag_chunks.lance").mkdir(parents=True)
    (lancedb / "rag_chunks.lance" / "data").mkdir(parents=True)

    results = verify_swarmind_setup.run_checks(
        global_dir=tmp_path, memory_root=tmp_path
    )
    assert results["memory_central"]["ok"] is False
    assert "RuscaDB" in results["memory_central"]["why"]


def test_verify_memoria_ok_con_ruscadb_sin_lancedb(tmp_path: Path) -> None:
    """RuscaDB es el check PRIMARIO: basta el backend nativo (LanceDB archivada).

    Escenario real 2026-11: la memoria central quedo solo con
    ``data/ruscadb.db`` y ``data/lancedb`` con ``.gitkeep``.
    """
    setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    check = verify_swarmind_setup.check_memory_central(tmp_path)

    assert check["ok"] is True, check["why"]
    assert "RuscaDB" in check["why"]
    assert check["where"].endswith("ruscadb.db")


def test_verify_prefiere_ruscadb_sobre_lancedb(tmp_path: Path) -> None:
    """Con ambos backends presentes, el reporte es RuscaDB (no legado)."""
    (tmp_path / "data" / "lancedb" / "rag_chunks.lance" / "data").mkdir(parents=True)
    setup_memory_central.ensure_memory_structure(memory_root=tmp_path)

    check = verify_swarmind_setup.check_memory_central(tmp_path)

    assert check["ok"] is True
    assert "RuscaDB" in check["why"]


def test_verify_ruscadb_ilegible_falla_cerrado(tmp_path: Path) -> None:
    """Un ruscadb.db corrupto falla con accion concreta (no degrada a LanceDB)."""
    (tmp_path / "data").mkdir(parents=True)
    (tmp_path / "data" / "ruscadb.db").write_bytes(b"corrupto")
    (tmp_path / "data" / "lancedb" / "rag_chunks.lance" / "data").mkdir(parents=True)

    check = verify_swarmind_setup.check_memory_central(tmp_path)

    assert check["ok"] is False
    assert "setup_memory_central" in check["why"]


@pytest.mark.parametrize(
    "name, expected_keys",
    [
        ("harness_global", {"ok", "why", "where"}),
        ("memory_central", {"ok", "why", "where"}),
        ("env_vars", {"ok"}),
    ],
)
def test_verify_reporta_todos_los_checks(
    tmp_path: Path, name: str, expected_keys: set[str]
) -> None:
    """run_checks reporta harness, memoria y env vars con detalle accionable."""
    results = verify_swarmind_setup.run_checks(global_dir=tmp_path)
    assert name in results, f"Falta check: {name}"
    assert expected_keys.issubset(results[name].keys()), f"Keys incompletas en {name}"


def test_memory_parity_es_no_fatal_en_health_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """memory_parity NO falla el exit code aunque detecte desbalance (Item 4).

    Contrato 14: el health-check sigue en SETUP OK (exit 0) si las caches
    dominan y las colecciones de valor estan vacias; solo avisa (warning).
    """
    from harness.memory_rag import memory_parity

    fake = memory_parity.ParityReport(
        cache_bytes=100_000, value_bytes=10,
        value_collections_empty=("a", "b", "c"), is_imbalanced=True,
    )
    monkeypatch.setattr(memory_parity, "audit_parity", lambda *_a, **_k: fake)

    check = verify_swarmind_setup.check_memory_parity(tmp_path)
    assert check["fatal"] is False
    assert check["ok"] is False  # avisa del desbalance

    # _report no debe marcar exit 1 por un check no fatal
    assert verify_swarmind_setup._report({"memory_parity": check}) == 0


# ---------------------------------------------------------------------------
# 4. Persistencia de env vars (Causa 3 ADR-0042)
# ---------------------------------------------------------------------------


def test_persist_env_no_pisa_pythonpath_existente(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """PYTHONPATH existente se preserva: el global se anade con ';'."""
    monkeypatch.setenv("PYTHONPATH", r"C:\otro\path")
    _clear_real_env(monkeypatch)
    monkeypatch.setattr(verify_swarmind_setup, "_GLOBAL_DIR", tmp_path / "global")
    monkeypatch.setattr(verify_swarmind_setup, "_MEMORY_ROOT", tmp_path / "mem")
    monkeypatch.setattr(verify_swarmind_setup.Path, "home", lambda: tmp_path)
    calls = _capture_system(monkeypatch)
    (tmp_path / "mem").mkdir(parents=True)

    result = verify_swarmind_setup.persist_env_vars()

    assert result["set_vars"]["PYTHONPATH"] == f"C:\\otro\\path;{tmp_path / 'global'}"
    # Los setx capturados deben apuntar a rutas tmp, NUNCA al entorno real
    assert all("pytest-of" in cmd or str(tmp_path) in cmd for cmd in calls), \
        "persist_env_vars escribio setx apuntando fuera del sandbox tmp"


def test_persist_env_detecta_dev_space(monkeypatch: pytest.MonkeyPatch,
                                       tmp_path: Path) -> None:
    """DEV_SPACE_ROOT se detecta del Documents real (DEV_SPACE con underscore)."""
    monkeypatch.setenv("PYTHONPATH", "")
    _clear_real_env(monkeypatch)
    monkeypatch.setattr(verify_swarmind_setup, "_GLOBAL_DIR", tmp_path / "global")
    monkeypatch.setattr(verify_swarmind_setup, "_MEMORY_ROOT", tmp_path / "mem")
    _capture_system(monkeypatch)
    (tmp_path / "mem").mkdir(parents=True)
    monkeypatch.setattr(verify_swarmind_setup.Path, "home", lambda: tmp_path)
    (tmp_path / "Documents" / "DEV_SPACE").mkdir(parents=True)

    result = verify_swarmind_setup.persist_env_vars()

    assert str(tmp_path / "Documents" / "DEV_SPACE") in result["set_vars"]["DEV_SPACE_ROOT"]


def test_persist_env_no_duplica_pythonpath(monkeypatch: pytest.MonkeyPatch,
                                           tmp_path: Path) -> None:
    """Si el global ya esta en PYTHONPATH, no se duplica (idempotente)."""
    gdir = tmp_path / "global"
    monkeypatch.setenv("PYTHONPATH", str(gdir))
    _clear_real_env(monkeypatch)
    monkeypatch.setattr(verify_swarmind_setup, "_GLOBAL_DIR", gdir)
    monkeypatch.setattr(verify_swarmind_setup, "_MEMORY_ROOT", tmp_path / "mem")
    _capture_system(monkeypatch)
    (tmp_path / "mem").mkdir(parents=True)

    result = verify_swarmind_setup.persist_env_vars()

    assert "PYTHONPATH" not in result["set_vars"]


# ---------------------------------------------------------------------------
# 5. Salud de backups de la memoria central (AC-MC4)
# ---------------------------------------------------------------------------


def _backup_dir(root: Path, ts: str) -> Path:
    """Crea un directorio de backup vacio con timestamp dado."""
    path = root / "backups" / f"ruscadb_{ts}" / "ruscadb"
    path.mkdir(parents=True)
    (path / "ruscadb.db").write_bytes(b"db")
    return path.parent


def test_backup_reciente_es_ok(tmp_path: Path) -> None:
    """Un backup dentro de 2*intervalo da check ok y no fatal."""
    from datetime import UTC, datetime

    ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    _backup_dir(tmp_path, ts)

    check = verify_swarmind_setup.check_memory_backup(tmp_path)

    assert check["ok"] is True
    assert check["fatal"] is False
    assert check["backups"] == 1
    assert check["age_hours"] is not None


def test_backup_vencido_avisa_sin_fallar(tmp_path: Path) -> None:
    """Un backup viejo es warning no fatal; _report devuelve 0."""
    _backup_dir(tmp_path, "20200101_000000")

    check = verify_swarmind_setup.check_memory_backup(tmp_path)

    assert check["ok"] is False
    assert check["fatal"] is False
    assert verify_swarmind_setup._report({"memory_backup": check}) == 0


def test_backup_sin_copias_avisa(tmp_path: Path) -> None:
    """Backup habilitado sin directorio de copias es warning no fatal."""
    check = verify_swarmind_setup.check_memory_backup(tmp_path)

    assert check["ok"] is False
    assert check["fatal"] is False
    assert check["backups"] == 0


def test_backup_deshabilitado_es_ok(tmp_path: Path) -> None:
    """Si la config deshabilita backup el check no exige copias."""
    (tmp_path / ".swarmind_config.json").write_text(
        '{"backup_enabled": false}', encoding="utf-8"
    )

    check = verify_swarmind_setup.check_memory_backup(tmp_path)

    assert check["ok"] is True
    assert check["enabled"] is False


def test_run_checks_incluye_memory_backup(tmp_path: Path) -> None:
    """run_checks reporta el check memory_backup."""
    results = verify_swarmind_setup.run_checks(
        global_dir=tmp_path, memory_root=tmp_path
    )

    assert "memory_backup" in results
