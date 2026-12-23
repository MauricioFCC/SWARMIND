"""Flujos de comandos, plan y ejecucion local extraidos de ``harness/run.py``.

Submodulo SP-18 de :mod:`harness.run`: contiene ``_handle_command``,
``_display_plan``, ``_display_final_output``, ``_build_local_executor``,
``_local_or_cloud`` y ``_try_local_execution``. Las funciones que dependen
de globales parcheables de la fachada las resuelven via ``harness.run`` en
tiempo de llamada para conservar exactamente los ``patch("harness.run.*")``
de los tests.
"""

from __future__ import annotations

from typing import Any, cast


def _handle_command_core(store: Any, cmd: str) -> bool:
    """Atiende comandos !evolve y !schedule; True si reconocio el comando."""
    from harness import run as _run

    if cmd.startswith("!evolve mutate"):
        _run._handle_evolve_mutate(store, cmd)
    elif cmd.startswith("!schedule add"):
        _run._handle_schedule_add(store, cmd)
    elif cmd.startswith("!schedule list"):
        _run._handle_schedule_list(store)
    else:
        return False
    return True


def _handle_db_command(store: Any, cmd: str) -> bool:
    """Atiende comandos !db principales; True si reconocio el comando."""
    from harness import run as _run

    if cmd.startswith("!db migrate"):
        _run._handle_db_migrate(store, cmd)
    elif cmd.startswith("!db capabilities"):
        _run._handle_db_capabilities()
    elif cmd.startswith("!db health"):
        _run._handle_db_health(store)
    elif cmd.startswith("!db backup"):
        _run._handle_db_backup(store, cmd)
    elif cmd.startswith("!db explain"):
        _run._handle_db_explain(store, cmd)
    elif cmd.startswith("!db time-travel"):
        _run._handle_db_time_travel(store, cmd)
    elif cmd.startswith("!db gc"):
        _run._handle_db_gc(store)
    else:
        return False
    return True


def _handle_db_command_extra(store: Any, cmd: str) -> bool:
    """Atiende comandos !db restantes; True si reconocio el comando."""
    from harness import run as _run

    if cmd.startswith("!db reconcile"):
        _run._handle_db_reconcile(store)
    elif cmd.startswith("!db list-imports"):
        _run._handle_db_list_imports()
    elif cmd.startswith("!db stats"):
        _run._handle_db_stats(store)
    elif cmd.startswith("!db rollback"):
        _run._handle_db_rollback(cmd)
    else:
        return False
    return True


def _handle_iteration_command(cmd: str) -> bool:
    """Atiende comandos !iteration; True si reconocio el comando."""
    from harness import run as _run

    if cmd.startswith("!iteration end"):
        _run._handle_iteration_end(cmd, _run.HARNESS_ROOT)
    elif cmd.startswith("!iteration quick"):
        _run._handle_iteration_quick(cmd, _run.HARNESS_ROOT)
    elif cmd.startswith("!iteration auto"):
        _run._handle_iteration_auto(cmd, _run.HARNESS_ROOT)
    elif cmd.startswith("!iteration history"):
        _run._handle_iteration_history(cmd)
    elif cmd.startswith("!iteration diff"):
        _run._handle_iteration_diff(cmd)
    elif cmd.startswith("!iteration report"):
        _run._handle_iteration_report()
    else:
        return False
    return True


def _handle_hooks_rag_command(store: Any, cmd: str) -> bool:
    """Atiende comandos !hooks y !rag; True si reconocio el comando."""
    from harness import run as _run

    if cmd.startswith("!hooks install"):
        _run._handle_hooks_install()
    elif cmd.startswith("!hooks uninstall"):
        _run._handle_hooks_uninstall()
    elif cmd.startswith("!hooks status"):
        _run._handle_hooks_status()
    elif cmd.startswith("!rag ingest"):
        _run._handle_rag_ingest(store, cmd)
    elif cmd.startswith("!rag stats"):
        _run._handle_rag_stats(store)
    else:
        return False
    return True


def _handle_agent_command(cmd: str) -> bool:
    """Atiende comandos !agent; True si reconocio el comando."""
    from harness import run as _run

    if cmd.startswith("!agent evolve"):
        from harness.evolve_loop.agent_builder import run_agent_evolution
        dry_run = "--dry-run" in cmd
        result = run_agent_evolution(dry_run=dry_run)
        _run.logger.info("[AgentEvolve] Built: %s | Pruned: %s | Stats: %s",
                         result["built"], result["pruned"], result["builder_stats"])
    elif cmd.startswith("!agent build"):
        from harness.evolve_loop.agent_builder import AgentBuilder
        builder = AgentBuilder()
        built = builder.build_agents_from_cognition()
        _run.logger.info("[AgentBuild] Created: %s", built)
    elif cmd.startswith("!agent prune"):
        from harness.evolve_loop.agent_builder import AgentPruner
        dry_run = "--dry-run" in cmd
        pruner = AgentPruner()
        pruned = pruner.prune_underperforming(dry_run=dry_run)
        _run.logger.info("[AgentPrune] Removed: %s", pruned)
    else:
        return False
    return True


def _handle_command(cmd: str) -> None:
    """Dispatch a !command to its handler."""
    from harness import run as _run

    store = _run._create_store()
    if _handle_command_core(store, cmd):
        return
    if _handle_db_command(store, cmd) or _handle_db_command_extra(store, cmd):
        return
    if _handle_iteration_command(cmd):
        return
    if _handle_hooks_rag_command(store, cmd):
        return
    if not _handle_agent_command(cmd):
        _run.logger.info("[Harness] Comando desconocido: %s", cmd)


def _print_plan_header(orch_result: Any, task: str) -> None:
    """Imprime cabecera y niveles del plan a ejecutar."""
    from harness import run as _run

    _run._safe_print()
    _run._safe_print(f"  {_run._cyan('ðŸ“< PLAN DE EJECUCIÓN')}")
    _run._safe_print(f"  {'─' * 50}")
    _run._safe_print(f"  Sesión: {orch_result.session_id}")
    _run._safe_print(f"  Tarea: {task[:100]}")
    _run._safe_print()

    for level_idx, level in enumerate(orch_result.plan.get_levels()):
        is_parallel = len(level) > 1
        mode = "⚡ PARALELO" if is_parallel else "→ SECUENCIAL"
        _run._safe_print(f"  Nivel {level_idx} ({mode}):")
        for s in level:
            deps = f" [espera: {', '.join(s.dependencies)}]" if s.dependencies else ""
            _run._safe_print(f"    ▸ [{s.agent}] {s.description}{deps}")
        _run._safe_print()
    _run._safe_print(f"  {'─' * 50}")
    _run._safe_print()


def _print_plan_current_level(current_level: Any) -> None:
    """Imprime el nivel actual del plan si existe."""
    from harness import run as _run

    if not current_level:
        return
    if len(current_level) == 1:
        st = current_level[0]
        _run._safe_print(f"  {_run._cyan('▶ Ejecutando:')} [{st['agent']}] {st['description']}")
    else:
        _run._safe_print(f"  {_run._cyan(f'▶ Ejecutando {len(current_level)} subtareas en PARALELO:')}")
        for st in current_level:
            _run._safe_print(f"    ▸ [{st['agent']}] {st['description']}")
    _run._safe_print()


def _print_plan_previous_results(previous_results: Any) -> None:
    """Imprime las subtareas completadas previamente."""
    from harness import run as _run

    if not previous_results:
        return
    _run._safe_print(f"  {_run._cyan('✅ Subtareas completadas:')}")
    for prev in previous_results:
        _run._safe_print(f"    ✓ [{prev['agent']}] {prev['description']}")
    _run._safe_print()


def _display_plan(orch_result: Any, task: str) -> None:
    """Display the execution plan to the user."""
    if not orch_result.is_new_plan:
        return

    _print_plan_header(orch_result, task)
    _print_plan_current_level(orch_result.current_level)
    _print_plan_previous_results(orch_result.previous_results)


def _display_final_output(orch_result: Any, target_agent: str, routing_source: str) -> None:
    """Display final output and status."""
    from harness import run as _run

    if orch_result.is_complete:
        _run._safe_print(f"\n  {_run._ok('ðŸŽ‰ ¡PLAN COMPLETO!')} Todas las subtareas han sido ejecutadas.")
        _run._safe_print(f"  El plan '{orch_result.session_id}' ha finalizado.")
    else:
        pending = len(orch_result.plan.subtasks) - sum(1 for s in orch_result.plan.subtasks if s.completed)
        if pending > 0:
            _run._safe_print(f"\n  {_run._warn(f'⏳ Quedan {pending} subtareas pendientes.')}")
            _run._safe_print("  Para continuar, escribe 'continuar' o el siguiente paso.")
        else:
            _run._safe_print(f"\n  {_run._cyan('i️  Usa este plan como guía para la implementación.')}")

    if orch_result.current_level:
        for st in orch_result.current_level:
            _run._safe_print(f"  ▶ [{st['agent']}] {st['description']}")

    _run.logger.info("[Harness] Tarea enrutada a @%s (%s) — sesión %s",
                     target_agent, routing_source, orch_result.session_id)


def _build_local_executor(
    client: Any, tiers: Any, vram_check: Any, llama_manager: Any, policy: Any,
) -> Any:
    """Construye el LocalExecutor aplicando la politica local-first.

    Args:
        client: OllamaClient real o fake (DI).
        tiers: Router de tiers; None = se construye del cliente.
        vram_check: Gate anti-OOM inyectable (None = guard real).
        llama_manager: Gestor del backend llama-swap (None = sin autostart).
        policy: LocalFirstPolicy o None (retrocompatible).

    Returns:
        LocalExecutor configurado (no arranca el backend aqui).
    """
    from harness.model_router.local_executor import LocalExecutor
    from harness.model_router.ollama_tiers import OllamaTierRouter

    allow_open_tasks = policy.allow_open_tasks if policy is not None else False
    return LocalExecutor(
        client=client,
        tiers=tiers if tiers is not None else OllamaTierRouter(client),
        vram_check=vram_check,
        backend_manager=llama_manager,
        allow_open_tasks=allow_open_tasks,
    )


def _local_or_cloud(out: Any, policy: Any) -> str | None:
    """Devuelve la respuesta local o None para que el flujo cloud siga.

    Args:
        out: LocalExecutionResult del intento local.
        policy: LocalFirstPolicy o None (retrocompatible).

    Returns:
        Respuesta local si se ejecuto; None si local no basta (el oraculo
        cloud toma el control cuando ``policy.cloud_oracle`` esta activo).
    """
    from harness import run as _run

    if not out.executed_locally:
        if policy is not None and policy.cloud_oracle:
            _run.logger.info(
                "[LocalExec] local no basta (%s); oraculo cloud toma el control",
                out.reason,
            )
        return None
    _run.logger.info("[LocalExec] %s", out.reason)
    return cast("str | None", out.output)


def _try_local_execution(
    task: str, routing_source: str, client: Any = None, tiers: Any = None,
    vram_check: Any = None, llama_manager: Any = None, policy: Any | None = None,
) -> str | None:
    """Ejecuta tareas locales tras routing local + HITL (ADR-0078/0085).

    Cierra el loop local: las tareas (cerradas y, con ``policy``, abiertas
    si ``allow_open_tasks``) se ejecutan en el tier local (0 tokens cloud).
    El cloud actua como oraculo de minima intervencion: si local no basta,
    se retorna None y el flujo cloud sigue intacto.

    Args:
        task: Descripcion de la tarea.
        routing_source: "local" o "cloud" (de _apply_model_routing).
        client: OllamaClient (DI para tests; None = real).
        tiers: OllamaTierRouter (DI para tests; None = real).
        vram_check: Gate anti-OOM (DI para tests; None = guard real).
        llama_manager: Gestor del backend llama-swap (DI para tests; None =
            real solo cuando se usa el cliente real).
        policy: LocalFirstPolicy (None = comportamiento previo, solo tareas
            cerradas via allowlist).

    Returns:
        Respuesta del modelo local, o None si no aplica (cloud sigue).
    """
    if routing_source != "local":
        return None
    return _execute_local(task, client, tiers, vram_check, llama_manager, policy)


def _execute_local(
    task: str, client: Any, tiers: Any, vram_check: Any,
    llama_manager: Any, policy: Any | None,
) -> str | None:
    """Ejecuta la tarea en el executor local y resuelve el fallback a cloud."""
    from harness import run as _run

    try:
        from harness.model_router.llama_swap_manager import LlamaSwapManager
        from harness.model_router.ollama_client import OllamaClient
    except ImportError as exc:
        _run.logger.warning("[LocalExec] modulos locales no disponibles: %s", exc)
        return None
    try:
        real_client = client if client is not None else OllamaClient()
        backend_manager = llama_manager
        if backend_manager is None and client is None:
            backend_manager = LlamaSwapManager()
        executor = _run._build_local_executor(
            real_client, tiers, vram_check, backend_manager, policy
        )
        allow_open = policy.allow_open_tasks if policy is not None else None
        out = executor.execute(task, allow_open=allow_open)
    except Exception as exc:  # noqa: BLE001 - fallback a cloud, nunca crashea run
        _run.logger.warning("[LocalExec] fallo, sigue flujo cloud: %s", exc)
        return None
    return _run._local_or_cloud(out, policy)
