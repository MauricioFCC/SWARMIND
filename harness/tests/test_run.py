"""
Tests para harness/run.py — entry point CLI del Harness.

Cubre: _parse_args, _show_usage, _handle_gateway_mode, _handle_daemon_mode,
_handle_command, _display_plan, _dispatch_task, _resolve_hitl_mode,
_ensure_rag_context, _create_task_and_lesson, _display_final_output,
_start_sandbox_if_needed, _check_memory_backend_or_exit, main.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def patch_harness_imports():
    """Parchea importaciones de modulo top-level y variables globales de run.py.

    run.py ejecuta codigo a nivel de modulo: inserts en sys.path, imports
    condicionales (lancedb, guardrails) y asignacion de HARNESS_ROOT.
    Parcheamos todo para que los tests sean deterministicos.
    """
    patches = [
        # Evita que sys.path.insert falle o modifique el path real
        patch("harness.run.get_project_root", return_value=Path("/fake/project")),
        patch("harness.run.get_harness_root", return_value=Path("/fake/harness")),
        # RuscaDB disponible: main() no debe salir por falta de backend
        patch(
            "harness.memory_rag.ruscadb.capabilities",
            return_value={"ruscadb_open": True},
        ),
        # run_full_pipeline disponible por defecto
        patch("harness.run.run_full_pipeline", MagicMock()),
        # Parchea loggers para evitar ruido
        patch("harness.run.logger"),
        patch("harness.run._safe_print"),
    ]
    for p in patches:
        p.start()
    yield
    for p in patches:
        p.stop()

@pytest.fixture
def mock_store():
    """Mock del store de memoria (factory)."""
    return MagicMock()

@pytest.fixture
def mock_orch_result():
    """Mock de resultado de TaskOrchestrator."""
    from types import SimpleNamespace

    mock_plan = MagicMock()
    mock_plan.get_levels.return_value = []
    mock_plan.subtasks = []
    mock_plan.errors = []

    result = SimpleNamespace(
        is_new_plan=True,
        session_id="test-session-001",
        target_agent="builder",
        session_status="plan-ready",
        current_level=[],
        previous_results=[],
        communication_log=[],
        is_complete=False,
        plan=mock_plan,
    )
    return result

class TestParseArgs:
    """Tests para _parse_args — parsing de argumentos CLI."""

    def test_sin_argumentos(self):
        """Debe retornar task=None y command=None sin argumentos."""
        with patch("harness.run.sys.argv", ["run.py"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["task"] is None
        assert parsed["command"] is None
        assert parsed["help"] is False
        assert parsed["daemon"] is False

    def test_task_simple(self):
        """Debe extraer la tarea como string."""
        with patch("harness.run.sys.argv", ["run.py", "implementa API REST"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["task"] == "implementa API REST"

    def test_flag_help(self):
        """Debe detectar --help."""
        with patch("harness.run.sys.argv", ["run.py", "--help"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["help"] is True

    def test_flag_daemon(self):
        """Debe detectar --daemon."""
        with patch("harness.run.sys.argv", ["run.py", "--daemon"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["daemon"] is True

    def test_flag_watch(self):
        """Debe detectar --watch."""
        with patch("harness.run.sys.argv", ["run.py", "--watch"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["watch"] is True

    def test_flag_gateway(self):
        """Debe detectar --gateway con valor."""
        with patch("harness.run.sys.argv", ["run.py", "--gateway", "slack"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["gateway"] == "slack"

    def test_flag_gateway_sin_valor(self):
        """Si --gateway es el ultimo arg, gateway=None."""
        with patch("harness.run.sys.argv", ["run.py", "--gateway"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["gateway"] is None

    def test_force_cloud(self):
        """Debe detectar --force-cloud."""
        with patch("harness.run.sys.argv", ["run.py", "--force-cloud", "@builder: crea API"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["force_cloud"] is True
        assert parsed["task"] == "@builder: crea API"

    def test_auto_pilot(self):
        """Debe detectar --auto-pilot."""
        with patch("harness.run.sys.argv", ["run.py", "--auto-pilot", "tarea"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["auto_pilot"] is True

    def test_hitl_sensitive(self):
        """Debe detectar --hitl-sensitive."""
        with patch("harness.run.sys.argv", ["run.py", "--hitl-sensitive", "tarea"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["hitl_sensitive"] is True

    def test_comando(self):
        """Debe detectar comandos !command."""
        with patch("harness.run.sys.argv", ["run.py", "!db stats"]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["command"] == "!db stats"

    def test_flags_combinaos(self):
        """Debe combinar multiples flags correctamente."""
        with patch("harness.run.sys.argv", [
            "run.py", "--force-cloud", "--auto-pilot",
            "@builder: crea endpoint",
        ]):
            from harness.run import _parse_args
            parsed = _parse_args()
        assert parsed["force_cloud"] is True
        assert parsed["auto_pilot"] is True
        assert parsed["task"] == "@builder: crea endpoint"

class TestShowUsage:
    """Tests para _show_usage — muestra ayuda."""

    def test_show_usage_llama_logger(self):
        """Debe llamar a logger.info varias veces."""
        with patch("harness.run.logger") as mock_log:
            from harness.run import _show_usage
            _show_usage()
        assert mock_log.info.call_count > 5

class TestHandleGatewayMode:
    """Tests para _handle_gateway_mode — modo gateway interactivo."""

    def test_gateway_activo(self):
        """Debe inicializar GatewayManager y procesar input."""
        mock_gm = MagicMock()
        mock_gm.list_active_gateways.return_value = ["cli"]
        mock_cli = MagicMock()
        mock_cli.is_active.return_value = True
        mock_gm.get_gateway.return_value = mock_cli

        with patch("harness.gateway.GatewayManager", return_value=mock_gm), \
             patch("harness.gateway.load_gateway_config",
                   return_value={"active_gateways": ["cli"]}), \
             patch("builtins.input", side_effect=["mensaje test", "exit"]):

            from harness.run import _handle_gateway_mode
            _handle_gateway_mode({"gateway": "cli"})

        assert mock_gm.send_all.call_count == 1

    def test_gateway_inactivo_sin_input(self):
        """Si CLI gateway no esta activa, no debe pedir input."""
        mock_gm = MagicMock()
        mock_cli = MagicMock()
        mock_cli.is_active.return_value = False
        mock_gm.get_gateway.return_value = mock_cli

        with patch("harness.gateway.GatewayManager", return_value=mock_gm), \
             patch("harness.gateway.load_gateway_config",
                   return_value={"active_gateways": []}):

            from harness.run import _handle_gateway_mode
            _handle_gateway_mode({"gateway": "telegram"})

class TestHandleDaemonMode:
    """Tests para _handle_daemon_mode — modo daemon."""

    def test_daemon_inicia_scheduler(self):
        """Debe crear el store de memoria y Scheduler, luego esperar Ctrl+C."""
        mock_sched = MagicMock()
        with patch("harness.run._create_store"), \
             patch("harness.orchestrator.scheduler.Scheduler",
                   return_value=mock_sched), \
             patch("time.sleep", side_effect=KeyboardInterrupt):

            from harness.run import _handle_daemon_mode
            _handle_daemon_mode()

        mock_sched.run_scheduler.assert_called_once()
        mock_sched.stop.assert_called_once()

class TestHandleCommand:
    """Tests para _handle_command — dispatch de !commands."""

    @pytest.fixture(autouse=True)
    def patch_store(self):
        """Parchea la factory de memoria para todos los tests de handle_command."""
        with patch("harness.run._create_store", return_value=MagicMock()):
            yield

    def test_evolve_mutate(self):
        """Debe llamar _handle_evolve_mutate para !evolve mutate."""
        with patch("harness.run._handle_evolve_mutate") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!evolve mutate @builder \"mejora\"")
        mock_fn.assert_called_once()

    def test_schedule_add(self):
        """Debe llamar _handle_schedule_add para !schedule add."""
        with patch("harness.run._handle_schedule_add") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!schedule add test --cron '0 * * * *' --task 'cmd'")
        mock_fn.assert_called_once()

    def test_schedule_list(self):
        """Debe llamar _handle_schedule_list para !schedule list."""
        with patch("harness.run._handle_schedule_list") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!schedule list")
        mock_fn.assert_called_once()

    def test_db_migrate(self):
        """Debe llamar _handle_db_migrate para !db migrate."""
        with patch("harness.run._handle_db_migrate") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db migrate")
        mock_fn.assert_called_once()

    def test_db_list_imports(self):
        """Debe llamar _handle_db_list_imports para !db list-imports."""
        with patch("harness.run._handle_db_list_imports") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db list-imports")
        mock_fn.assert_called_once()

    def test_db_stats(self):
        """Debe llamar _handle_db_stats para !db stats."""
        with patch("harness.run._handle_db_stats") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db stats")
        mock_fn.assert_called_once()

    def test_db_rollback(self):
        """Debe llamar _handle_db_rollback para !db rollback."""
        with patch("harness.run._handle_db_rollback") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db rollback /path/backup")
        mock_fn.assert_called_once()

    def test_db_capabilities(self):
        """Debe llamar _handle_db_capabilities para !db capabilities."""
        with patch("harness.run._handle_db_capabilities") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db capabilities")
        mock_fn.assert_called_once()

    def test_db_health(self):
        """Debe llamar _handle_db_health para !db health."""
        with patch("harness.run._handle_db_health") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db health")
        mock_fn.assert_called_once()

    def test_db_backup(self):
        """Debe llamar _handle_db_backup para !db backup."""
        with patch("harness.run._handle_db_backup") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db backup /tmp/backup")
        mock_fn.assert_called_once()

    def test_db_gc(self):
        """Debe llamar _handle_db_gc para !db gc."""
        with patch("harness.run._handle_db_gc") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db gc")
        mock_fn.assert_called_once()

    def test_db_reconcile(self):
        """Debe llamar _handle_db_reconcile para !db reconcile."""
        with patch("harness.run._handle_db_reconcile") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!db reconcile")
        mock_fn.assert_called_once()

    def test_iteration_end(self):
        """Debe llamar _handle_iteration_end para !iteration end."""
        with patch("harness.run._handle_iteration_end") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!iteration end")
        mock_fn.assert_called_once()

    def test_iteration_quick(self):
        """Debe llamar _handle_iteration_quick para !iteration quick."""
        with patch("harness.run._handle_iteration_quick") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!iteration quick")
        mock_fn.assert_called_once()

    def test_iteration_auto(self):
        """Debe llamar _handle_iteration_auto para !iteration auto."""
        with patch("harness.run._handle_iteration_auto") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!iteration auto")
        mock_fn.assert_called_once()

    def test_iteration_history(self):
        """Debe llamar _handle_iteration_history para !iteration history."""
        with patch("harness.run._handle_iteration_history") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!iteration history")
        mock_fn.assert_called_once()

    def test_iteration_diff(self):
        """Debe llamar _handle_iteration_diff para !iteration diff."""
        with patch("harness.run._handle_iteration_diff") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!iteration diff --last")
        mock_fn.assert_called_once()

    def test_iteration_report(self):
        """Debe llamar _handle_iteration_report para !iteration report."""
        with patch("harness.run._handle_iteration_report") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!iteration report")
        mock_fn.assert_called_once()

    def test_hooks_install(self):
        """Debe llamar _handle_hooks_install para !hooks install."""
        with patch("harness.run._handle_hooks_install") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!hooks install")
        mock_fn.assert_called_once()

    def test_hooks_uninstall(self):
        """Debe llamar _handle_hooks_uninstall para !hooks uninstall."""
        with patch("harness.run._handle_hooks_uninstall") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!hooks uninstall")
        mock_fn.assert_called_once()

    def test_hooks_status(self):
        """Debe llamar _handle_hooks_status para !hooks status."""
        with patch("harness.run._handle_hooks_status") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!hooks status")
        mock_fn.assert_called_once()

    def test_rag_ingest(self):
        """Debe llamar _handle_rag_ingest para !rag ingest."""
        with patch("harness.run._handle_rag_ingest") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!rag ingest")
        mock_fn.assert_called_once()

    def test_rag_stats(self):
        """Debe llamar _handle_rag_stats para !rag stats."""
        with patch("harness.run._handle_rag_stats") as mock_fn:
            from harness.run import _handle_command
            _handle_command("!rag stats")
        mock_fn.assert_called_once()

    def test_agent_evolve(self):
        """Debe ejecutar run_agent_evolution para !agent evolve."""
        with patch("harness.evolve_loop.agent_builder.run_agent_evolution",
                   return_value={"built": 2, "pruned": 1, "builder_stats": {}}):
            from harness.run import _handle_command
            _handle_command("!agent evolve")

    def test_agent_evolve_dry_run(self):
        """Debe pasar dry_run=True si --dry-run esta presente."""
        with patch("harness.evolve_loop.agent_builder.run_agent_evolution",
                   return_value={"built": 0, "pruned": 0, "builder_stats": {}}) as mock_fn:
            from harness.run import _handle_command
            _handle_command("!agent evolve --dry-run")
        mock_fn.assert_called_once_with(dry_run=True)

    def test_agent_build(self):
        """Debe ejecutar AgentBuilder para !agent build."""
        mock_builder = MagicMock()
        mock_builder.build_agents_from_cognition.return_value = ["agent1"]
        with patch("harness.evolve_loop.agent_builder.AgentBuilder", return_value=mock_builder):
            from harness.run import _handle_command
            _handle_command("!agent build")

    def test_agent_prune(self):
        """Debe ejecutar AgentPruner para !agent prune."""
        mock_pruner = MagicMock()
        mock_pruner.prune_underperforming.return_value = ["old_agent"]
        with patch("harness.evolve_loop.agent_builder.AgentPruner", return_value=mock_pruner):
            from harness.run import _handle_command
            _handle_command("!agent prune")
        mock_pruner.prune_underperforming.assert_called_once_with(dry_run=False)

    def test_comando_desconocido(self):
        """Debe loggear warning para comandos desconocidos."""
        with patch("harness.run.logger") as mock_log:
            from harness.run import _handle_command
            _handle_command("!comando-inexistente")
        mock_log.info.assert_called_with(
            "[Harness] Comando desconocido: %s", "!comando-inexistente"
        )

class TestResolveHitlMode:
    """Tests para _resolve_hitl_mode — determina modo HITL."""

    def test_auto_pilot(self):
        """Debe retornar 'auto_pilot' si auto_pilot=True."""
        from harness.run import _resolve_hitl_mode
        assert _resolve_hitl_mode({"auto_pilot": True}) == "auto_pilot"

    def test_hitl_sensitive(self):
        """Debe retornar 'hitl_sensitive' si hitl_sensitive=True."""
        from harness.run import _resolve_hitl_mode
        assert _resolve_hitl_mode({"hitl_sensitive": True}) == "hitl_sensitive"

    def test_default_hitl(self):
        """Debe retornar 'hitl' si no hay flags especiales."""
        from harness.run import _resolve_hitl_mode
        assert _resolve_hitl_mode({}) == "hitl"

    def test_auto_pilot_priority(self):
        """Auto-pilot tiene prioridad sobre hitl-sensitive."""
        from harness.run import _resolve_hitl_mode
        result = _resolve_hitl_mode({"auto_pilot": True, "hitl_sensitive": True})
        assert result == "auto_pilot"

class TestCheckMemoryBackendOrExit:
    """Tests para _check_memory_backend_or_exit (RuscaDB es el unico backend)."""

    def test_ruscadb_disponible_no_sale(self):
        """Con simbolos RuscaDB disponibles no debe llamar a sys.exit."""
        with patch("harness.memory_rag.ruscadb.capabilities",
                   return_value={"ruscadb_open": True}), \
             patch("harness.run.sys.exit") as mock_exit:
            from harness.run import _check_memory_backend_or_exit
            _check_memory_backend_or_exit()
        mock_exit.assert_not_called()

    def test_sin_ruscadb_sale_con_error(self):
        """Sin DLL de RuscaDB debe salir con codigo 1 y diagnostico."""
        with patch("harness.memory_rag.ruscadb.capabilities",
                   return_value={"ruscadb_open": False}), \
             patch("harness.run.sys.exit") as mock_exit:
            from harness.run import _check_memory_backend_or_exit
            _check_memory_backend_or_exit()
        mock_exit.assert_called_once_with(1)
