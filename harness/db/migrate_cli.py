"""
DB Migration CLI — Interfaz de línea de comandos para migración de bases de datos.

Extraída de migrate_db.py para separar concerns.
"""
from __future__ import annotations

import argparse
import logging
from typing import Any

from harness.db.migrate_engine import DBMigrator

logger = logging.getLogger(__name__)


def _print_result(result: dict[str, Any]) -> None:
    """Pretty-print resultado de migracion."""
    if result["migrated_collections"]:
        logger.info("  [OK] Migradas: %s", ", ".join(result["migrated_collections"]))
    if result["created"]:
        logger.info("  [NEW] Creadas: %s", ", ".join(result["created"]))
    if result["skipped"]:
        for s in result["skipped"]:
            logger.info("  [SKIP] %s", s)
    if result["errors"]:
        for e in result["errors"]:
            logger.info("  [ERROR] %s", e)
    if result.get("backup_path"):
        logger.info("  [BACKUP] %s", result["backup_path"])


def _build_parser() -> argparse.ArgumentParser:
    """Construye el parser CLI del migrador de bases de datos."""
    parser = argparse.ArgumentParser(
        description="Migrador de bases de datos LanceDB del Harness",
    )
    parser.add_argument("--scan", action="store_true",
                        help="Escanea imports disponibles en harness/db/import/")
    parser.add_argument("--migrate", type=str, nargs="?", const="all",
                        help="Migra imports (omitiendo ruta = todos; o pasa ruta especifica)")
    parser.add_argument("--stats", type=str, nargs="?", const="",
                        help="Muestra estadisticas de la BD activa (o ruta especifica)")
    parser.add_argument("--rollback", type=str,
                        help="Restaura desde un directorio _backup_<timestamp>/")
    parser.add_argument("--detect", type=str,
                        help="Detecta formato de una BD especifica (ruta)")
    return parser


def _handle_scan(migrator: DBMigrator) -> None:
    """Ejecuta la accion --scan y registra las bases detectadas.

    Args:
        migrator: Migrador de bases de datos.
    """
    imports = migrator.scan_imports()
    if imports:
        logger.info("\n[DB] Bases de datos detectadas (%d):", len(imports))
        for imp in imports:
            logger.info(
                "  * %s: %d colecciones, %s",
                imp["name"], len(imp["collections"]), imp["estimated_size_human"],
            )
            for coll in imp["collections"]:
                logger.info("    - %s", coll)
    else:
        logger.info("\n[DB] No se detectaron bases de datos en import/")


def _handle_migrate(migrator: DBMigrator, target: str) -> None:
    """Ejecuta la accion --migrate sobre todas las bases o una ruta.

    Args:
        migrator: Migrador de bases de datos.
        target: ``all`` o ruta especifica de la base.
    """
    if target == "all":
        imports = migrator.scan_imports()
        if not imports:
            logger.info("\n[DB] No hay bases para migrar.")
            return
        for imp in imports:
            logger.info("\n[DB] Migrando: %s...", imp["name"])
            result = migrator.migrate(imp["path"])
            _print_result(result)
    else:
        logger.info("\n[DB] Migrando: %s...", target)
        result = migrator.migrate(target)
        _print_result(result)


def _handle_stats(migrator: DBMigrator, db_path: str | None) -> None:
    """Ejecuta la accion --stats y registra el resumen de la BD.

    Args:
        migrator: Migrador de bases de datos.
        db_path: Ruta especifica de la BD o None para la activa.
    """
    stats = migrator.get_stats(db_path)
    logger.info("\n[DB] Estadisticas de BD:")
    logger.info("  Path:   %s", stats.get("path", "N/A"))
    logger.info("  Chunks: %d", stats["total_chunks"])
    logger.info("  Tamano: %s", stats.get("size_human", "N/A"))
    logger.info("  Ultima mod: %s", stats.get("last_modified", "N/A"))
    logger.info("  Colecciones:")
    for coll in stats["collections"]:
        if coll["count"] >= 0:
            logger.info("    * %s: %d registros", coll["name"], coll["count"])
        else:
            logger.info("    * %s: ERROR %s", coll["name"], coll.get("error", ""))
    if "error" in stats:
        logger.info("  [ERROR] %s", stats["error"])


def _handle_rollback(migrator: DBMigrator, backup_path: str) -> None:
    """Ejecuta la accion --rollback y registra el resultado.

    Args:
        migrator: Migrador de bases de datos.
        backup_path: Directorio de backup a restaurar.
    """
    success = migrator.rollback(backup_path)
    if success:
        logger.info("\n[DB] Base restaurada desde: %s", backup_path)
    else:
        logger.info("\n[DB] Error al restaurar desde: %s", backup_path)


def _handle_detect(migrator: DBMigrator, db_path: str) -> None:
    """Ejecuta la accion --detect y registra el formato detectado.

    Args:
        migrator: Migrador de bases de datos.
        db_path: Ruta de la BD a inspeccionar.
    """
    info = migrator.detect_format(db_path)
    logger.info("\n[DB] Formato: %s", info["status"])
    logger.info("  Colecciones (%d): %s", len(info["collections"]), ", ".join(info["collections"]))
    if info["differences"]:
        logger.info("  Diferencias (%d):", len(info["differences"]))
        for d in info["differences"]:
            logger.info("    %s", d)


def main() -> None:
    """Entry point para ejecucion directa: python harness/db/migrate_db.py."""
    parser = _build_parser()
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO,
        format="[migrate] %(levelname)s %(message)s",
    )
    migrator = DBMigrator()
    if args.scan:
        _handle_scan(migrator)
        return
    if args.migrate:
        _handle_migrate(migrator, args.migrate)
        return
    if args.stats is not None:
        _handle_stats(migrator, args.stats or None)
        return
    if args.rollback:
        _handle_rollback(migrator, args.rollback)
        return
    if args.detect:
        _handle_detect(migrator, args.detect)
        return
    parser.print_help()


if __name__ == "__main__":
    main()
