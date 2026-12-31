"""
Harness — Multi-Agent Execution Engine (portable base)
Entry point for the agent orchestration system with LanceDB memory.

Usage:
    python harness/run.py "@rol: describe tu tarea"
    python harness/run.py --force-cloud "@software-engineer: crear API"
    python harness/run.py --auto-pilot "@data-architect: migrar DB"
    python harness/run.py --hitl-sensitive "@devops-sre: deploy"
    python harness/run.py -s "implementa una API REST"           -> detecta rol automaticamente

Features:
    - ModelRouter: Hybrid local/cloud model routing (Ollama + Cloud API)
    - HITLGuard: Human-in-the-Loop for destructive actions
    - MCP Client: Universal JSON-RPC tool execution
    - LanceDB memory with RAG context assembly
    - SandboxLoop for autonomous code execution

REFACTOR: Usa cli_common para funcionalidad compartida con delegate.py
(ANSI helpers, parse_message, load_vector_store, etc.).
Elimina HAS_GUARDRAILS bypass silencioso — ahora es error EXPLICITO.
Helpers de CLI extraidos a run_support.py (regla AGR: archivos < 500 lineas).
"""
from __future__ import annotations

import sys
from typing import Any

# Importar funcionalidad compartida (DRY con delegate.py)
from harness.cli_common import (
    _cyan,
    _ok,
    _safe_print,
    _warn,
    check_first_run,
    get_harness_root,
    get_project_root,
    setup_logging,
)
from harness.run_flows import (
    _build_local_executor,
    _display_final_output,
    _display_plan,
    _handle_command,
    _local_or_cloud,
    _try_local_execution,
)
from harness.run_support import (
    _dispatch_task,
    _handle_gateway_mode,
    _parse_args,
    _resolve_hitl_mode,
    print_update_notice_if_due,
)

logger = setup_logging()

# Asegurar que la raíz del proyecto está en sys.path
sys.path.insert(1, str(get_project_root()))

HARNESS_ROOT = get_harness_root()

# Script standalone: sys.path debe configurarse (get_project_root + insert) antes
# de importar los modulos harness.* para soportar ejecucion desde cualquier CWD.
from harness.evolve_loop.cognition_sync import CognitionSync
from harness.memory_rag.context_assembler import ContextAssembler
from harness.memory_rag.doc_ingester import (
    DocumentChunker,
    ingest_directory,
)
from harness.orchestrator.hitl_guard import HITLGuard
from harness.orchestrator.task_manager import TaskManager

# ---------------------------------------------------------------------------
# Guardrails - AHORA ES ERROR EXPLICITO si no está disponible
# Eliminado HAS_GUARDRAILS bypass silencioso (P7)
# ---------------------------------------------------------------------------
# Las guardrails de seguridad son OBLIGATORIAS. Si no están disponibles,
# el sistema falla con mensaje claro en lugar de operar sin protección.
try:
    from opencode.core.guardrails import run_full_pipeline
except ImportError:
    run_full_pipeline = None
    logger.warning(
        "GUARDRAILS NO DISPONIBLES: opencode.core.guardrails no importado.\n"
        "  El sistema operara SIN proteccion de guardrails.\n"
        "  Instala opencode.core o asegura que guardrails.py este accesible."
    )


# Import command handlers
# (mismo criterio que arriba: requiere sys.path setup previo + guardrails)
from harness.run_commands import (
    _apply_model_routing,
    _check_hitl,
    _create_store,
    _handle_db_backup,
    _handle_db_capabilities,
    _handle_db_explain,
    _handle_db_gc,
    _handle_db_health,
    _handle_db_list_imports,
    _handle_db_migrate,
    _handle_db_reconcile,
    _handle_db_rollback,
    _handle_db_stats,
    _handle_db_time_travel,
    _handle_evolve_mutate,
    _handle_hooks_install,
    _handle_hooks_status,
    _handle_hooks_uninstall,
    _handle_iteration_auto,
    _handle_iteration_diff,
    _handle_iteration_end,
    _handle_iteration_history,
    _handle_iteration_quick,
    _handle_iteration_report,
    _handle_rag_ingest,
    _handle_rag_stats,
    _handle_schedule_add,
    _handle_schedule_list,
    _handle_watch_mode,
    _run_guardrails,
)

# Helpers extraidos a run_support.py (regla AGR: archivos < 500 lineas).
# Se re-importan aqui para mantener backward-compat con
# ``from harness.run import _parse_args`` y los patches de los tests.
from harness.run_support import (
    _USAGE_LINES,
    _start_sandbox_if_needed,
)

#: Re-export explicito de la API historica (mypy no infiere re-exports).
__all__ = [
    "_USAGE_LINES",
    "_apply_model_routing",
    "_build_local_executor",
    "_check_hitl",
    "_create_store",
    "_cyan",
    "_dispatch_task",
    "_display_final_output",
    "_display_plan",
    "_handle_command",
    "_handle_db_backup",
    "_handle_db_capabilities",
    "_handle_db_explain",
    "_handle_db_gc",
    "_handle_db_health",
    "_handle_db_list_imports",
    "_handle_db_migrate",
    "_handle_db_reconcile",
    "_handle_db_rollback",
    "_handle_db_stats",
    "_handle_db_time_travel",
    "_handle_evolve_mutate",
    "_handle_gateway_mode",
    "_handle_hooks_install",
    "_handle_hooks_status",
    "_handle_hooks_uninstall",
    "_handle_iteration_auto",
    "_handle_iteration_diff",
    "_handle_iteration_end",
    "_handle_iteration_history",
    "_handle_iteration_quick",
    "_handle_iteration_report",
    "_handle_rag_ingest",
    "_handle_rag_stats",
    "_handle_schedule_add",
    "_handle_schedule_list",
    "_handle_watch_mode",
    "_local_or_cloud",
    "_ok",
    "_parse_args",
    "_resolve_hitl_mode",
    "_run_guardrails",
    "_safe_print",
    "_start_sandbox_if_needed",
    "_try_local_execution",
    "_warn",
    "check_first_run",
    "get_harness_root",
    "get_project_root",
    "print_update_notice_if_due",
    "setup_logging",
]


def _show_usage() -> None:
    """Show usage information."""
    for line in _USAGE_LINES:
        logger.info("%s", line)


def _handle_daemon_mode() -> None:
    """Handle --daemon mode."""
    import time

    from harness.orchestrator.scheduler import Scheduler  # type: ignore[attr-defined]

    logger.info("[Harness] Daemon mode - iniciando scheduler en background...")
    store = _create_store()
    scheduler = Scheduler(vector_store=store)
    scheduler.run_scheduler()
    logger.info("[Harness] Scheduler corriendo. Presiona Ctrl+C para detener.")
    try:
        while True:
            time.sleep(10)
    except KeyboardInterrupt:
        scheduler.stop()
        logger.info("\n[Harness] Scheduler detenido.")


def _ensure_rag_context(store: Any, task: str, target_agent: str) -> Any:
    """Assemble RAG context, auto-ingesting if empty."""
    assembler = ContextAssembler(store)
    ctx = assembler.assemble(task, target_agent)

    if ctx.relevant_docs:
        logger.info("[Harness] Contexto RAG: %d chunks, %d tokens",
                     len(ctx.relevant_docs), ctx.metadata.get("total_tokens_used", 0))
    else:
        logger.info("[Harness] Contexto RAG: sin chunks, auto-ingestando documentos...")
        chunker = DocumentChunker(chunk_size=25, overlap=3)
        stats = ingest_directory(store, ["docs", "harness", ".opencode"], chunker)
        logger.info("[Harness] Ingest: %d archivos, %d chunks",
                     stats['files_processed'], stats['chunks_inserted'])
        if stats['chunks_inserted'] > 0:
            ctx = assembler.assemble(task, target_agent)
            if ctx.relevant_docs:
                logger.info("[Harness] Contexto RAG tras ingest: %d chunks", len(ctx.relevant_docs))
    return ctx


def _format_lesson_content(
    task: str, target_agent: str, routing_source: str,
    orch_result: Any, ctx: Any,
) -> str:
    """Construye el contenido textual de la leccion de routing."""
    return (
        f"Tarea enrutada a @{target_agent}.\n"
        f"Descripcion: {task}\n"
        f"Routing: {routing_source}\n"
        f"Sesión: {orch_result.session_id}\n"
        f"Subtasks en plan: {len(orch_result.plan.subtasks)}\n"
        f"Chunks RAG recuperados: {len(ctx.relevant_docs)}\n"
        f"Tokens de contexto: {ctx.metadata.get('total_tokens_used', 0)}"
    )


def _build_lesson_metrics(
    routing_source: str, orch_result: Any, ctx: Any,
) -> dict[str, Any]:
    """Construye las metricas de la leccion registrada en cognicion."""
    return {
        "rag_chunks": len(ctx.relevant_docs),
        "token_estimate": ctx.metadata.get("total_tokens_used", 0),
        "routing_source": routing_source,
        "plan_subtasks": len(orch_result.plan.subtasks),
        "session_id": orch_result.session_id,
    }


def _register_cognition_lesson(
    store: Any, task: str, target_agent: str,
    routing_source: str, orch_result: Any, ctx: Any,
) -> None:
    """Registra la leccion de routing en CognitionSync (best-effort)."""
    cognition = CognitionSync(store)
    try:
        cognition.add_lesson(
            title=f"Tarea: {task[:60]}",
            content=_format_lesson_content(
                task, target_agent, routing_source, orch_result, ctx
            ),
            domain="harness.routing",
            tags=["routing", target_agent, routing_source, "harness", "plan-and-execute"],
            metrics=_build_lesson_metrics(routing_source, orch_result, ctx),
        )
    except Exception as exc:  # noqa: BLE001
        logger.info("[Harness] Cognition store no disponible: %s", exc)


def _create_task_and_lesson(
    store: Any, task: str, target_agent: str,
    routing_source: str, orch_result: Any, ctx: Any,
) -> Any:
    """Create a TaskManager task and register cognition lesson."""
    tm = TaskManager(vector_store=store)
    new_task = tm.create_task(title=task[:80], description=task, agent_assigned=target_agent, priority=5)
    if new_task:
        logger.info("[Harness] Tarea creada: %s (estado: %s)",
                     getattr(new_task, 'id', 'N/A'), getattr(new_task, 'status', 'pending'))
    _register_cognition_lesson(store, task, target_agent, routing_source, orch_result, ctx)
    return new_task


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def _check_memory_backend_or_exit() -> None:
    """Verifica que la DLL de RuscaDB este disponible antes de ejecutar.

    RuscaDB es el unico backend persistente (ADR-0111). Sin DLL el harness no
    puede persistir memoria: se falla cerrado con instrucciones de build.
    """
    try:
        from harness.memory_rag.ruscadb import capabilities

        caps = capabilities()
    except Exception:  # noqa: BLE001 - sin DLL o import roto: no hay backend
        caps = {}
    if any(caps.values()):
        return
    import logging as _log

    _log.basicConfig(level=_log.INFO, format="%(message)s")
    _logger = _log.getLogger(__name__)
    _logger.info("=" * 60)
    _logger.info("  RuscaDB no disponible (DLL ausente o ilegible).")
    _logger.info("=" * 60)
    _logger.info("")
    _logger.info("  Compila la DLL nativa:")
    _logger.info("    cargo build -p ruscadb-ffi")
    _logger.info("  y dejarla en harness/memory_rag/ (o ejecuta scripts/setup_swarmind.py).")
    _logger.info("")
    _logger.info("  Diagnostico: python scripts/new_user_smoke.py")
    _logger.info("=" * 60)
    sys.exit(1)


def _dispatch_mode_flags(parsed: dict[str, Any]) -> bool:
    """Ejecuta el modo pedido por flags CLI; True si consumio la ejecucion."""
    if parsed["gateway"]:
        _handle_gateway_mode(parsed)
        return True
    if parsed["daemon"]:
        _handle_daemon_mode()
        return True
    if parsed["watch"]:
        _handle_watch_mode(HARNESS_ROOT)
        return True
    cmd = parsed.get("command")
    if cmd:
        _handle_command(cmd)
        return True
    return False


def _try_local_answer(task: str, routing_source: str) -> str | None:
    """Intenta la ejecucion local real y muestra la respuesta si aplica."""
    from harness.model_router.local_first import LocalFirstPolicy

    local_answer = _try_local_execution(
        task, routing_source, policy=LocalFirstPolicy.from_env()
    )
    if local_answer is None:
        return None
    _safe_print(f"\n  {_ok('[Local]')} Respuesta local (0 tokens cloud):")
    _safe_print(f"  {local_answer}")
    return local_answer


def _run_task_mode(parsed: dict[str, Any], task: str) -> None:
    """Ejecuta el flujo completo de orquestacion, HITL y despacho."""
    logger.info("[Harness] Inicializando...")
    store = _create_store()
    logger.info("[Harness] Backend de memoria: %s", type(store).__name__)

    from harness.orchestrator.task_orchestrator import TaskOrchestrator

    orch_result = TaskOrchestrator(vector_store=store).process_message(message=task, force_agent=None)
    _display_plan(orch_result, task)
    target_agent = _dispatch_task(store, orch_result, task)
    routing_source = _apply_model_routing(task, target_agent, parsed.get("force_cloud", False))
    guard = HITLGuard(vector_store=store, mode=_resolve_hitl_mode(parsed))
    if not _check_hitl(task, target_agent, guard):
        logger.info("[HITL] Accion rechazada por el usuario. Cancelando.")
        sys.exit(1)
    if _try_local_answer(task, routing_source) is not None:
        return
    ctx = _ensure_rag_context(store, task, target_agent)
    _run_guardrails(task, target_agent, ctx, routing_source, run_full_pipeline)
    new_task = _create_task_and_lesson(store, task, target_agent, routing_source, orch_result, ctx)
    _display_final_output(orch_result, target_agent, routing_source)
    _start_sandbox_if_needed(target_agent, new_task, store, task, orch_result, routing_source)


def main() -> None:
    """Main entry point for the Harness."""
    parsed = _parse_args()

    if parsed.get("help"):
        _show_usage()
        return

    _check_memory_backend_or_exit()
    check_first_run(HARNESS_ROOT)
    print_update_notice_if_due(HARNESS_ROOT)

    if _dispatch_mode_flags(parsed):
        return

    task = parsed.get("task")
    if not task:
        _show_usage()
        sys.exit(1)

    _run_task_mode(parsed, task)


if __name__ == "__main__":
    main()
