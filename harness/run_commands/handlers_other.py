"""run_commands handlers varios (rag/db/hooks/evolve/schedule/watch)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import harness.run_commands as _rc
from harness.self_update import (
    Action,
    apply_update,
    audit_log,
    check_remote,
    fmt_version,
)


def _handle_rag_ingest(store, cmd: str) -> None:
    """Handle ``!rag ingest [--dir <path>] [--docs]``."""
    from harness.memory_rag.doc_ingester import ingest_project_directory

    directory, include_docs = _resolve_rag_ingest_target(cmd)
    if not directory.is_dir():
        _rc.logger.info("[RAG] Directorio no encontrado: %s", directory)
        return
    _run_rag_ingest(directory, include_docs, ingest_project_directory)


def _resolve_rag_ingest_target(cmd: str) -> tuple[Path, bool]:
    """Parsea ``--dir`` y ``--docs`` de ``!rag ingest``.

    Args:
        cmd: Comando completo.

    Returns:
        Tuple ``(directorio, incluir_docs)`` a ingerir.
    """
    parts = cmd.split()
    target_dir = None
    if "--dir" in parts:
        idx = parts.index("--dir")
        target_dir = parts[idx + 1] if idx + 1 < len(parts) else None
    include_docs = "--docs" in parts
    if target_dir:
        directory = Path(target_dir).resolve()
    else:
        # Default: project root (excluye harness/ y .opencode/ por RAG_EXCLUDE)
        directory = Path(__file__).resolve().parent.parent.parent
    return directory, include_docs


def _run_rag_ingest(
    directory: Path, include_docs: bool, ingest_fn: Any
) -> None:
    """Ejecuta el ingest RAG y registra el resultado o el error.

    Args:
        directory: Directorio fuente a ingerir.
        include_docs: Si True incluye documentacion.
        ingest_fn: Funcion de ingest inyectada.
    """
    _rc.logger.info("[RAG] Ingestando desde: %s (docs=%s)", directory, include_docs)
    start = _rc.time.time()
    try:
        stats = ingest_fn(
            str(directory), show_progress=True, include_docs=include_docs
        )
        elapsed = _rc.time.time() - start
        _rc.logger.info(
            "[RAG] \u2705 Completado: %d archivos, %d chunks en %.1fs",
            stats.get("files_processed", 0),
            stats.get("chunks_inserted", 0),
            elapsed,
        )
        if stats.get("errors", 0):
            _rc.logger.warning("[RAG] \u26a0\ufe0f %d errores", stats["errors"])
    except Exception as e:  # noqa: BLE001
        _rc.logger.error("[RAG] \u274c Error: %s", e)


def _parse_rag_query(raw: str) -> tuple[str, str, bool]:
    """Separa consulta, ``--mode`` y ``--rerank`` de ``!rag search``."""
    tokens = raw.split()
    mode = ""
    if "--mode" in tokens:
        index = tokens.index("--mode")
        mode = tokens[index + 1] if index + 1 < len(tokens) else ""
        del tokens[index : index + 2]
    rerank = "--rerank" in tokens
    query = " ".join(token for token in tokens if not token.startswith("--")).strip()
    return query, mode, rerank


def _handle_rag_search(store, cmd: str) -> None:
    """Handle ``!rag search ...`` con GraphRAG, FTS avanzado y rerank."""
    query, mode, rerank = _parse_rag_query(cmd[len("!rag search") :].strip())
    if not query:
        _rc.logger.info("[RAG] Uso: !rag search <consulta> [--mode exact|fuzzy] [--rerank]")
        return
    collections = store.list_collections()
    collection = "rag_chunks" if "rag_chunks" in collections else "memory"
    if collection not in collections:
        _rc.logger.info("[RAG] No hay colecciones con contenido. Ejecuta '!rag ingest'.")
        return
    results = _rag_candidates(store, collection, query, mode)
    if rerank and results and callable(getattr(store, "rerank", None)):
        results = store.rerank(collection, query, results, top_k=5)
    _log_rag_hits(query, collection, results)


def _rag_candidates(store, collection: str, query: str, mode: str) -> list[dict]:
    """Candidatos por FTS avanzado (con ``--mode``) o GraphRAG dual-level."""
    if mode and callable(getattr(store, "fts_search_mode", None)):
        return store.fts_search_mode(collection, query, mode=mode, top_k=5)
    if mode:
        _rc.logger.info("[RAG] Store sin FTS por modo; uso GraphRAG")
    from harness.memory_rag.graph_rag_retriever import GraphRAGRetriever

    return GraphRAGRetriever(store, collection=collection, depth=2).retrieve(
        query, top_k=5
    )


def _log_rag_hits(query: str, collection: str, results: list[dict]) -> None:
    """Imprime los resultados de ``!rag search`` (o el aviso de vacío)."""
    if not results:
        _rc.logger.info("[RAG] Sin resultados para: %s", query)
        return
    _rc.logger.info("[RAG] %d resultados en '%s':", len(results), collection)
    for rank, item in enumerate(results, start=1):
        text = (item.get("text") or "").replace("\n", " ")[:160]
        _rc.logger.info("  %d. [%.4f] %s", rank, item.get("score", 0.0), text)


def _handle_rag_stats(store) -> None:
    """Handle ``!rag stats`` — muestra estadisticas de la BD RAG."""
    colls = store.list_collections()
    _rc.logger.info("")
    _rc.logger.info("[RAG] Colecciones disponibles: %s", colls)
    if "rag_chunks" in colls:
        try:
            stats = store.get_collection_stats("rag_chunks")
            _rc.logger.info("[RAG] Coleccion 'rag_chunks':")
            _rc.logger.info("  Items: %d", stats.get("item_count", 0))
            _rc.logger.info("  Ultima actualizacion: %s", stats.get("last_updated", "N/A"))
        except Exception as exc:  # noqa: BLE001
            _rc.logger.info("[RAG] Coleccion 'rag_chunks' existe (error al obtener stats: %s)", exc)
            _rc.logger.info("  (Esto es normal si la BD esta vacia o es una version reciente de LanceDB)")
    else:
        _rc.logger.info("[RAG] Coleccion 'rag_chunks' no existe. Ejecuta '!rag ingest'.")
    _rc.logger.info("")


# ── DB Commands ──────────────────────────────────────────────────────

def _handle_db_migrate(store, cmd: str) -> None:
    """Handle ``!db migrate [--path <ruta>]``."""
    from harness.db.migrate_db import DBMigrator
    migrator = DBMigrator()
    parts = cmd.split()
    if "--path" in parts:
        idx = parts.index("--path")
        custom_path = parts[idx + 1] if idx + 1 < len(parts) else None
        if custom_path:
            result = migrator.migrate(custom_path)
        else:
            _rc.logger.info("[DB] Especifica una ruta: !db migrate --path <ruta>")
            return
    else:
        imports = migrator.scan_imports()
        if not imports:
            _rc.logger.info("[DB] No hay bases para migrar.")
            return
        for imp in imports:
            _rc.logger.info(f"[DB] Migrando '{imp['name']}'...")
            result = migrator.migrate(imp["path"])
    _log_migration_result(result)


def _log_migration_result(result: dict[str, Any]) -> None:
    """Registra el resumen de una migracion de base de datos.

    Args:
        result: Diccionario devuelto por ``DBMigrator.migrate``.
    """
    if result.get("migrated_collections"):
        _rc.logger.info("[DB] Migradas: {}".format(", ".join(result["migrated_collections"])))
    if result.get("created"):
        _rc.logger.info("[DB] Creadas: {}".format(", ".join(result["created"])))
    for s in result.get("skipped", []):
        _rc.logger.info(f"[DB] SKIP: {s}")
    for e in result.get("errors", []):
        _rc.logger.info(f"[DB] ERROR: {e}")
    if result.get("backup_path"):
        _rc.logger.info("[DB] Backup: {}".format(result["backup_path"]))


def _handle_db_list_imports() -> None:
    """Handle ``!db list-imports``."""
    from harness.db.migrate_db import DBMigrator
    migrator = DBMigrator()
    imports = migrator.scan_imports()
    if imports:
        _rc.logger.info(f"\n[DB] Bases detectadas ({len(imports)}):")
        for imp in imports:
            colls = ", ".join(imp["collections"])
            _rc.logger.info("  * {}: {} ({})".format(imp["name"], colls, imp["estimated_size_human"]))
    else:
        _rc.logger.info("[DB] No se detectaron bases de datos en import/")


def _handle_db_rollback(cmd: str) -> None:
    """Handle ``!db rollback <backup_path>``."""
    from harness.db.migrate_db import DBMigrator
    parts = cmd.split(maxsplit=2)
    if len(parts) < 2:
        _rc.logger.info("[DB] Uso: !db rollback <ruta_del_backup>")
        return
    backup_path = parts[2] if len(parts) > 2 else ""
    if not backup_path:
        _rc.logger.info("[DB] Uso: !db rollback <ruta_del_backup>")
        return
    migrator = DBMigrator()
    success = migrator.rollback(backup_path)
    if success:
        _rc.logger.info(f"[DB] Base restaurada desde: {backup_path}")
    else:
        _rc.logger.info(f"[DB] Error al restaurar desde: {backup_path}")


# ── Iteration End ───────────────────────────────────────────────────















# ── Hooks ────────────────────────────────────────────────────────────

def _handle_hooks_install() -> None:
    """Handle ``!hooks install`` — installs the pre-commit hook."""
    from harness.scripts.install_hooks import install_hook
    _rc.logger.info("[Harness] Instalando hook pre-commit...")
    install_hook()


def _handle_hooks_uninstall() -> None:
    """Handle ``!hooks uninstall`` — uninstalls the pre-commit hook."""
    from harness.scripts.install_hooks import uninstall_hook
    _rc.logger.info("[Harness] Desinstalando hook pre-commit...")
    uninstall_hook()

__all__ = [
    "_handle_db_list_imports",
    "_handle_db_migrate",
    "_handle_db_rollback",
    "_handle_hooks_install",
    "_handle_hooks_uninstall",
    "_handle_rag_ingest",
    "_handle_rag_stats",
]

# ---------------------------------------------------------------------------
# !update (self-update desde runtime; spec self-update-notice.md)
# ---------------------------------------------------------------------------


def _handle_update(cmd: str, harness_root: Path | None) -> None:
    """``!update check|apply|audit``: auto-actualizacion con guards.

    Rutea a las funciones puras de ``harness.self_update`` usando el journal
    default del repo (``.swarmind/update_log.jsonl``). El ``apply`` respeta los
    guards anti-reversion (ff-only, dirty worktree, max_seen); el downgrade
    forzado requiere ``--allow-downgrade`` y ``--justification=...``.

    Si ``harness_root`` no es un clon git (instalacion global de opencode), usa
    el camino de sello: ``check_install``/``apply_install``.
    """
    repo = Path(harness_root or Path.cwd()).resolve()
    log_path = repo / ".swarmind" / "update_log.jsonl"
    accion, allow_downgrade, justification = _parse_update_args(cmd)
    if accion == "audit":
        _log_update_audit(log_path)
        return
    if not (repo / ".git").exists() and _handle_install_update_if_stamped(repo, accion):
        return
    check = check_remote(repo) if accion in {"check", "apply"} else None
    if accion == "check":
        _log_update_check(check)
        return
    _apply_update_with_guards(repo, log_path, check, allow_downgrade, justification)


def _log_update_audit(log_path: Path) -> None:
    """Registra las violaciones del journal de actualizaciones.

    Args:
        log_path: Ruta al archivo ``update_log.jsonl``.
    """
    violations = audit_log(log_path)
    _rc.logger.info(
        "!update audit | violaciones=%d %s",
        len(violations),
        violations[:5],
    )


def _handle_install_update_if_stamped(repo: Path, accion: str) -> bool:
    """Despacha a la ruta de instalacion si existe sello de version.

    Args:
        repo: Directorio de la instalacion.
        accion: Accion solicitada (``check`` o ``apply``).

    Returns:
        True si la instalacion tenia sello y fue atendida.
    """
    from harness.self_update.install import read_stamp

    if read_stamp(repo) is not None:
        _handle_install_update(repo, accion)
        return True
    return False


def _handle_install_update(repo: Path, accion: str) -> None:
    """``!update`` sobre una copia instalada (sin ``.git``): sello + ls-remote.

    Args:
        repo: Directorio de la instalacion global.
        accion: ``check`` o ``apply``.
    """
    from harness.self_update import apply_install, check_install

    if accion == "check":
        _log_install_check(check_install(repo))
        return
    result = apply_install(repo)
    _log_install_apply(result)
    if result.action == "failed":
        _rc.logger.error("!update install | apply fallo: %s", result.detail)


def _log_install_check(check: Any) -> None:
    """Registra el estado de una instalacion frente al remoto.

    Args:
        check: Resultado de ``check_install``.
    """
    _rc.logger.info(
        "!update install | estado=%s local=%s remote=%s branch=%s detalle=%s",
        check.state.value,
        check.local_commit[:7] or "?",
        check.remote_commit[:7] or "?",
        check.branch or "?",
        check.detail,
    )


def _log_install_apply(result: Any) -> None:
    """Registra el resultado de aplicar una actualizacion instalada.

    Args:
        result: Resultado de ``apply_install``.
    """
    _rc.logger.info(
        "!update install | accion=%s changed=%s detail=%s from=%s to=%s",
        result.action,
        result.changed,
        result.detail,
        result.from_commit[:7] or "?",
        result.to_commit[:7] or "?",
    )


def _parse_update_args(cmd: str) -> tuple[str, bool, str]:
    """Parsea ``!update``: accion (default check), flag y justification."""
    tokens = cmd.split()[1:]
    accion = next((t for t in tokens if t in {"check", "apply", "audit"}), "check")
    allow = "--allow-downgrade" in tokens
    justification = ""
    for token in tokens:
        if token.startswith("--justification="):
            justification = token.split("=", 1)[1].strip()
    return accion, allow, justification


def _log_update_check(check) -> None:
    """Log del estado frente al remoto (sin mutar nada)."""
    remote_v = check.remote_version
    _rc.logger.info(
        "!update | estado=%s behind=%d ahead=%d local=%s remote=%s",
        check.state.value,
        check.behind,
        check.ahead,
        fmt_version(check.local_version),
        fmt_version(remote_v) if remote_v is not None else "?",
    )


def _apply_update_with_guards(
    repo: Path, log_path: Path, check, allow: bool, justification: str
) -> None:
    """Aplica con los guards anti-reversion y reporta el resultado."""
    result = apply_update(
        check,
        repo=repo,
        log_path=log_path,
        allow_downgrade=allow,
        downgrade_justification=justification,
    )
    _rc.logger.info(
        "!update | accion=%s changed=%s detail=%s from=%s to=%s",
        result.action.value,
        result.changed,
        result.detail,
        fmt_version(result.from_version),
        fmt_version(result.to_version),
    )
    if result.action is Action.FAILED:
        _rc.logger.error("!update | apply fallo: %s", result.detail)
