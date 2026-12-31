"""
verify_swarmind_setup.py — Health-check del setup Swarmind en un PC.

Verifica que el harness global y la memoria central esten correctamente
instalados y usables (ADR-0042: diagnostico en PC nuevo). Detecta las
causas raiz conocidas ANTES de que fallen los tests TDD:

  1. ``harness_global`` — el harness en ``~/.config/opencode/harness`` debe
     ser un paquete importable (``__init__.py`` + ``__main__.py``). Si falta,
     ``import harness`` resuelve al local o falla.
  2. ``memory_central`` — ``<Documents>/Memory_Proyects`` debe existir con
     colecciones LanceDB en ``data/lancedb``. Si falta, TDD falla al persistir
     memoria (ADR-0038).
  3. ``env_vars`` — ``MEMORY_ROOT``/``DEV_SPACE_ROOT`` informativos (opcional:
     el script funciona con fallback portable a ``Path.home()``).

Cada check reporta WHAT (que fallo) + WHY (causa) + WHERE (ubicacion).

Uso:
    python scripts/verify_swarmind_setup.py             # Todos los checks
    python scripts/verify_swarmind_setup.py --quiet     # Solo exit code
    python scripts/verify_swarmind_setup.py --dry-run   # Simular (no escribe)
    python scripts/verify_swarmind_setup.py --fix       # Crear memoria central si falta
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

# Timeout del comando setx (Windows): evita cuelgues del health-check.
_SETX_TIMEOUT_SECONDS = 30

# Rutas portables (ADR-0035): env var con fallback a Path.home()
_GLOBAL_DIR = Path(
    os.environ.get(
        "OPENCODE_GLOBAL_DIR",
        str(Path.home() / ".config" / "opencode"),
    )
)
_MEMORY_ROOT = Path(
    os.environ.get(
        "MEMORY_ROOT",
        str(Path.home() / "Documents" / "Memory_Proyects"),
    )
)

#: Colecciones volatiles (cache/logs regenerables) que no cuentan como "valor".
_VOLATILE = frozenset({"semantic_cache", "agent_workspace_logs"})


def _ruscadb_path(memory_root: Path) -> Path:
    """Resuelve la ruta de RuscaDB (config de la memoria central o default).

    Args:
        memory_root: Raiz de la memoria central.

    Returns:
        Ruta del archivo ``ruscadb.db`` (exista o no).
    """
    config = memory_root / ".swarmind_config.json"
    if config.is_file():
        try:
            data = json.loads(config.read_text(encoding="utf-8"))
            configured = data.get("ruscadb_path")
            if configured:
                return Path(configured)
        except (OSError, ValueError) as exc:
            logger.debug("No se pudo leer/parsing %s: %s", config, exc)
    return memory_root / "data" / "ruscadb.db"


def _count_ruscadb_collections(db_path: Path) -> int:
    """Cuenta colecciones abriendo RuscaDB en modo readonly (sin mutar).

    Args:
        db_path: Archivo RuscaDB.

    Returns:
        Numero de colecciones (0 si no existe o no se puede abrir).
    """
    if not db_path.is_file():
        return 0
    try:
        from harness.memory_rag.ruscadb_store import RuscaDBStore

        store = RuscaDBStore(db_path=str(db_path), readonly=True)
        try:
            return len(store.list_collections())
        finally:
            store.close()
    except Exception as exc:  # noqa: BLE001 - health-check defensivo
        logger.debug("RuscaDB no legible en %s: %s", db_path, exc)
        return 0


def check_harness_global(global_dir: Path | None = None) -> dict:
    """Verifica que el harness global sea un paquete importable.

    Args:
        global_dir: Directorio global de opencode (default: env/Path.home()).

    Returns:
        Dict con ok, why, where.
    """
    gdir = global_dir or _GLOBAL_DIR
    init_py = gdir / "harness" / "__init__.py"
    main_py = gdir / "harness" / "__main__.py"
    missing = [p.name for p in (init_py, main_py) if not p.is_file()]
    if not missing:
        return {
            "ok": True,
            "why": "Paquete harness completo en el global (importable).",
            "where": str(gdir / "harness"),
        }
    return {
        "ok": False,
        "why": f"Harness global incompleto: faltan {', '.join(missing)}. "
        "import harness / python -m harness fallan y TDD importa el local.",
        "where": str(gdir / "harness"),
    }


def check_memory_central(memory_root: Path | None = None) -> dict:
    """Verifica la memoria central: RuscaDB es el unico backend.

    WHAT: desde el ciclo 11.102 LanceDB sale de la ecuacion; la memoria general
    vive en ``data/ruscadb.db``. WHY: un unico SSOT evita dividir la memoria y
    elimina dependencias de motores legacy. WHERE: setup + health-check.

    Args:
        memory_root: Raiz de memoria (default: env/Path.home()).

    Returns:
        Dict con ok, why, where.
    """
    root = memory_root or _MEMORY_ROOT
    rusca_db = _ruscadb_path(root)
    rusca_cols = _count_ruscadb_collections(rusca_db)
    if rusca_cols > 0:
        return {
            "ok": True,
            "why": f"Memoria central OK con {rusca_cols} colecciones RuscaDB (backend nativo, memoria general unica).",
            "where": str(rusca_db),
        }

    return {
        "ok": False,
        "why": "Memoria central incompleta: 0 colecciones RuscaDB. "
        "TDD falla al persistir/recuperar memoria. "
        "Ejecutar: python scripts/setup_memory_central.py",
        "where": str(rusca_db),
    }


def _persisted_user_vars() -> dict[str, str]:
    """Lee env vars persistidas a nivel de usuario (Windows registry / shell rc).

    Returns:
        Dict de variables persistidas (MEMORY_ROOT, DEV_SPACE_ROOT, PYTHONPATH).
    """
    persisted: dict[str, str] = {}
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
                for name in ("MEMORY_ROOT", "DEV_SPACE_ROOT", "PYTHONPATH"):
                    try:
                        value, _ = winreg.QueryValueEx(key, name)
                        if isinstance(value, str) and value:
                            persisted[name] = value
                    except FileNotFoundError as exc:
                        logger.debug(
                            "verify_swarmind_setup: %s no persistida en registro: %s",
                            name,
                            exc,
                        )
                        continue
        except OSError:
            return persisted
    return persisted


def check_env_vars() -> dict:
    """Reporta env vars relevantes (informativo, no bloqueante).

    Considera tanto la sesion actual como las persistidas a nivel de usuario
    (Causa 3 ADR-0042: ``setx`` aplica a nuevas terminales).

    Returns:
        Dict con ok, why, where y env (dict de variables).
    """
    current = {
        "MEMORY_ROOT": os.environ.get("MEMORY_ROOT", ""),
        "DEV_SPACE_ROOT": os.environ.get("DEV_SPACE_ROOT", ""),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
    }
    persisted = _persisted_user_vars()
    merged = {k: current[k] or persisted.get(k, "") for k in current}
    set_vars = [k for k, v in merged.items() if v]
    origin = "sesion actual" if any(current.values()) else "persistidas (nuevas sesiones)"
    return {
        "ok": bool(set_vars),
        "why": f"{len(set_vars)}/3 env vars ({origin}). Opcional: el sistema usa fallback portable a Path.home().",
        "where": "entorno de usuario",
        "env": merged,
    }


def persist_env_vars() -> dict:
    """Persiste MEMORY_ROOT, DEV_SPACE_ROOT y PYTHONPATH a nivel de usuario.

    Resuelve la Causa 3 del ADR-0042 (PYTHONPATH vacio): los proyectos sin
    ``harness/`` local necesitan poder importar el harness del global.
    Idempotente: no sobreescribe PYTHONPATH existente (append con ';'),
    y solo setea DEV_SPACE_ROOT si el directorio existe.

    Windows: ``setx`` (persistente). Unix: ``~/.bashrc``/``~/.zshrc``.

    Returns:
        Dict con ok, why, set_vars (variables persistidas).
    """
    set_vars: dict[str, str] = {}
    gdir = _GLOBAL_DIR
    mem = _MEMORY_ROOT

    # MEMORY_ROOT: solo si el directorio existe
    if mem.is_dir() and not os.environ.get("MEMORY_ROOT"):
        set_vars["MEMORY_ROOT"] = str(mem)

    # DEV_SPACE_ROOT: detectar raiz de proyectos en Documents (convencion
    # con underscore); la ruta exacta puede overridearse via deploy_local.json
    dev_space = Path.home() / "Documents" / "DEV_SPACE"
    if dev_space.is_dir() and not os.environ.get("DEV_SPACE_ROOT"):
        set_vars["DEV_SPACE_ROOT"] = str(dev_space)

    # PYTHONPATH: append del global sin pisar lo existente
    current_pp = os.environ.get("PYTHONPATH", "")
    if str(gdir) not in current_pp.split(";"):
        set_vars["PYTHONPATH"] = f"{current_pp};{gdir}".lstrip(";")

    if os.name == "nt":
        for k, v in set_vars.items():
            # subprocess sin shell: evita inyeccion de comandos (CWE-78) sobre
            # los valores de PATH/PYTHONPATH (antes os.system con f-string).
            subprocess.run(
                ["setx", k, v],
                capture_output=True,
                text=True,
                check=False,
                timeout=_SETX_TIMEOUT_SECONDS,
            )
    else:
        rc_path = Path.home() / ".bashrc"
        lines = [f'export {k}="{v}"' for k, v in set_vars.items()]
        with rc_path.open("a", encoding="utf-8") as fh:
            fh.write("\n# SWARMIND (verify_swarmind_setup)\n" + "\n".join(lines) + "\n")

    return {
        "ok": not set_vars or True,
        "why": f"{len(set_vars)} env vars persistidas para nuevas sesiones."
        " Abre una terminal nueva para que tomen efecto.",
        "where": "entorno de usuario (setx / shell rc)",
        "set_vars": set_vars,
    }


def _ruscadb_value_stats(db_path: Path) -> tuple[list[str], list[str]] | None:
    """Clasifica colecciones RuscaDB en con-datos vs vacias (excluye volatiles).

    Args:
        db_path: Archivo RuscaDB.

    Returns:
        ``(con_datos, vacias)`` o ``None`` si no se puede abrir.
    """
    try:
        from harness.memory_rag.ruscadb_store import RuscaDBStore

        store = RuscaDBStore(db_path=str(db_path), readonly=True)
        try:
            con_datos: list[str] = []
            vacias: list[str] = []
            for col in store.list_collections():
                if col in _VOLATILE:
                    continue
                stats = store.get_collection_stats(col)
                (con_datos if stats.get("count", 0) > 0 else vacias).append(col)
            return con_datos, vacias
        finally:
            store.close()
    except Exception as exc:  # noqa: BLE001 - health-check defensivo
        logger.debug("RuscaDB no auditable en %s: %s", db_path, exc)
        return None


def check_memory_parity(memory_root: Path | None = None) -> dict:
    """Seccion NO fatal: estado de las colecciones de valor de la memoria.

    Item 4 (docs/specs/memory-optimality.md): alerta cuando las caches
    regenerables dominan el almacenamiento mientras las colecciones de VALOR
    (datos que sostienen decisiones) estan vacias. Con RuscaDB como backend
    unico se reportan filas por coleccion; con LanceDB (legado) se mantiene la
    auditoria por bytes. Es INFORMATIVA: nunca hace fallar el exit code.

    Args:
        memory_root: Raiz de memoria (default: env/Path.home()).

    Returns:
        Dict con ok, why, where y ``fatal=False``.
    """
    root = memory_root or _MEMORY_ROOT
    rusca_db = _ruscadb_path(root)
    if rusca_db.is_file():
        stats = _ruscadb_value_stats(rusca_db)
        if stats is None:
            return {
                "ok": True,
                "why": "RuscaDB presente pero no auditable (se omite paridad).",
                "where": str(rusca_db),
                "fatal": False,
            }
        con_datos, vacias = stats
        return {
            "ok": True,
            "why": f"RuscaDB: {len(con_datos)} colecciones de valor con datos, "
            f"{len(vacias)} vacias (normal en instalacion nueva). "
            "Caches volatiles excluidas del balance.",
            "where": str(rusca_db),
            "fatal": False,
        }

    db_dir = root / "data" / "lancedb"
    try:
        from harness.memory_rag.memory_parity import audit_parity
    except ImportError as exc:
        # Degradacion suave en PC fresco: sin harness importable no hay paridad.
        logger.debug("memory_parity no disponible (harness no importable): %s", exc)
        return {
            "ok": True,
            "why": "Paridad de memoria no disponible (harness no importable).",
            "where": str(db_dir),
            "fatal": False,
        }
    report = audit_parity(db_dir)
    if report.is_imbalanced:
        why = (
            f"DESBALANCE caches-vs-valor: cache={report.cache_bytes}B domina >4x "
            f"valor={report.value_bytes}B; {len(report.value_collections_empty)} "
            "colecciones de valor vacias. WHY: cache regenerable no aporta recall "
            "(Item 3). ACCION: poblar colecciones de valor / barrer caches "
            "(SemanticCache.clear_expired)."
        )
        return {"ok": False, "why": why, "where": str(db_dir), "fatal": False}
    return {
        "ok": True,
        "why": f"Paridad OK: cache={report.cache_bytes}B vs valor={report.value_bytes}B.",
        "where": str(db_dir),
        "fatal": False,
    }


def check_version_parity(repo_root: Path | None = None, global_dir: Path | None = None) -> dict:
    """Compara la version del repo con el sello de la instalacion global.

    opencode carga la copia global (``~/.config/opencode``): si su sello
    ``.swarmind/install.json`` declara otra version que ``pyproject.toml``, el
    runtime y el repo divergen (features nuevas ausentes o downgrade).

    Args:
        repo_root: Raiz del repo (testable); default: ``parents[1]`` del script.
        global_dir: Directorio global opencode (testable).

    Returns:
        Dict con ``ok``, ``why``, ``where`` y ``fatal`` (falso si no aplica).
    """
    repo = repo_root or Path(__file__).resolve().parents[1]
    global_path = global_dir or _GLOBAL_DIR
    pyproject = repo / "pyproject.toml"
    stamp = global_path / ".swarmind" / "install.json"
    if not pyproject.is_file():
        return {
            "ok": True,
            "why": "sin repo local: paridad repo<->global no aplica",
            "where": str(repo),
            "fatal": False,
        }
    if not stamp.is_file():
        return {
            "ok": False,
            "why": "instalacion global sin sello .swarmind/install.json",
            "where": str(stamp),
            "fatal": False,
        }
    try:
        local = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        local_version = str(local.get("project", {}).get("version", ""))
        remote_version = str(json.loads(stamp.read_text(encoding="utf-8")).get("version", ""))
    except (OSError, ValueError) as exc:
        return {
            "ok": False,
            "why": f"no se pudo leer version: {type(exc).__name__}: {exc}",
            "where": f"{pyproject} | {stamp}",
            "fatal": True,
        }
    if local_version == remote_version and local_version:
        return {
            "ok": True,
            "why": f"repo y global en la misma version ({local_version})",
            "where": str(stamp),
            "fatal": True,
        }
    return {
        "ok": False,
        "why": (f"drift de version: repo={local_version or '?'} global={remote_version or '?'}"),
        "where": str(stamp),
        "fatal": True,
    }


def _backup_config(root: Path) -> dict:
    """Lee ``.swarmind_config.json`` con defaults seguros si falta o es ilegible."""
    try:
        data = json.loads((root / ".swarmind_config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _backup_ts(path: Path) -> datetime:
    """Timestamp UTC de un backup por nombre ``<prefijo>_YYYYMMDD_HHMMSS``."""
    try:
        raw = path.name.split("_", 1)[1]
        return datetime.strptime(raw, "%Y%m%d_%H%M%S").replace(tzinfo=UTC)
    except (IndexError, ValueError):
        return datetime.fromtimestamp(path.stat().st_mtime, tz=UTC)


def _backup_dirs(root: Path) -> list[Path]:
    """Directorios de backup ``ruscadb_*``/``lancedb_*`` del mas nuevo al mas viejo."""
    backups = root / "backups"
    if not backups.is_dir():
        return []
    return sorted(
        (
            p
            for p in backups.iterdir()
            if p.is_dir() and p.name.startswith(("ruscadb_", "lancedb_"))
        ),
        key=_backup_ts,
        reverse=True,
    )


def check_memory_backup(memory_root: Path | None = None) -> dict:
    """Health-check no fatal de los backups de la memoria central.

    Args:
        memory_root: Raiz de la memoria central (default: ``_MEMORY_ROOT``).

    Returns:
        Dict con ok, why, where, fatal=False, backups, age_hours y enabled.
    """
    root = memory_root or _MEMORY_ROOT
    cfg = _backup_config(root)
    enabled = bool(cfg.get("backup_enabled", True))
    interval = int(cfg.get("backup_interval_hours", 24) or 24)
    backups = _backup_dirs(root)
    where = str(root / "backups")
    datos: dict = {
        "fatal": False,
        "backups": len(backups),
        "age_hours": None,
        "enabled": enabled,
        "where": where,
    }
    if not enabled:
        return {**datos, "ok": True, "why": "backup deshabilitado en config"}
    if not backups:
        return {**datos, "ok": False, "why": "backup habilitado sin copias en backups/"}
    age = (datetime.now(UTC) - _backup_ts(backups[0])).total_seconds() / 3600
    ok = age <= interval * 2
    why = (
        f"backup reciente (hace {age:.1f} h; intervalo {interval} h)"
        if ok
        else f"backup vencido (hace {age:.1f} h > {interval * 2} h)"
    )
    return {**datos, "ok": ok, "why": why, "age_hours": round(age, 1)}


def run_checks(global_dir: Path | None = None, memory_root: Path | None = None) -> dict:
    """Ejecuta todos los health-checks del setup.

    Args:
        global_dir: Directorio global opencode (testable).
        memory_root: Raiz de memoria (testable).

    Returns:
        Dict con resultados por check (ok, why, where).
    """
    return {
        "harness_global": check_harness_global(global_dir),
        "memory_central": check_memory_central(memory_root),
        "memory_parity": check_memory_parity(memory_root),
        "memory_backup": check_memory_backup(memory_root),
        "version_parity": check_version_parity(None, global_dir),
        "env_vars": check_env_vars(),
    }


def _report(results: dict) -> int:
    """Imprime el reporte y devuelve exit code.

    Args:
        results: Dict de run_checks.

    Returns:
        0 si todo ok, 1 si algun check falla.
    """
    logger.info("=" * 60)
    logger.info("🔍 SWARMIND SETUP VERIFICATION (ADR-0042)")
    logger.info("=" * 60)
    exit_code = 0
    for name, check in results.items():
        fatal = check.get("fatal", True)
        if check["ok"]:
            status = "✅"
        elif fatal:
            status = "❌"
        else:
            # Check no fatal (p. ej. memory_parity): avisa sin fallar el setup.
            status = "⚠️"
        logger.info("%s %-15s WHAT: %s", status, name, check["why"])
        logger.info("   WHERE: %s", check["where"])
        if "env" in check:
            for k, v in check["env"].items():
                logger.info("   %s = %s", k, v or "(vacío)")
        if check.get("set_vars"):
            for k, v in check["set_vars"].items():
                logger.info("   ➕ persistido: %s = %s", k, v)
        if not check["ok"] and fatal:
            exit_code = 1
    logger.info("=" * 60)
    if exit_code == 0:
        logger.info("🎉 SETUP OK: harness global + memoria central listos para TDD.")
    else:
        logger.error("  ❌ Setup incompleto: corrige los checks marcados con ❌ (ver ADR-0042 para mitigaciones).")
    return exit_code


def _fix_memory() -> bool:
    """Crea la memoria central si falta (idempotente).

    Returns:
        True si la memoria central quedo OK.
    """
    try:
        from .setup_memory_central import ensure_memory_structure
    except ImportError:  # ejecucion directa: sys.path[0] es scripts/
        from setup_memory_central import ensure_memory_structure

    ensure_memory_structure()
    result = check_memory_central()
    return result["ok"]


def main() -> None:
    """CLI principal del health-check."""
    parser = argparse.ArgumentParser(description="Verifica setup Swarmind en este PC")
    parser.add_argument("--quiet", action="store_true", help="Solo exit code")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simular: aceptado por compatibilidad, nunca escribe (ignora --fix/--persist-env)",
    )
    parser.add_argument("--fix", action="store_true", help="Crear memoria central si falta")
    parser.add_argument(
        "--persist-env", action="store_true", help="Persistir MEMORY_ROOT/DEV_SPACE_ROOT/PYTHONPATH (Causa 3 ADR-0042)"
    )
    args = parser.parse_args()

    if args.dry_run:
        args.fix = False
        args.persist_env = False

    if args.fix and not check_memory_central()["ok"]:
        logger.info("🔧 Creando memoria central (fix ADR-0042)...")
        _fix_memory()

    if args.persist_env:
        logger.info("🔧 Persistiendo env vars (Causa 3 ADR-0042)...")
        persist_env_vars()

    results = run_checks()
    exit_code = _report(results)
    if args.quiet:
        print(exit_code)
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
