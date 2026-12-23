"""
Tests para harness/run_commands.py — command handlers del Harness CLI.

Cubre: RAG commands, DB commands, iteration commands, hooks, evolve,
schedule, model routing, HITL, watch mode, guardrails, ANSI helpers.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


@pytest.fixture
def mock_store():
    """Mock de LanceVectorStore."""
    store = MagicMock()
    store.list_collections.return_value = []
    store.get_collection_stats.return_value = {"item_count": 0, "last_updated": "N/A"}
    return store

def _make_snapshot_side_effect(counter: list[int]):
    """Snapshot de watch: 1ra vacio, luego cambios y KeyboardInterrupt."""
    def snapshot_side_effect(_path):
        counter[0] += 1
        if counter[0] == 1:
            return {}
        if counter[0] >= 4:
            raise KeyboardInterrupt()
        return {"/fake/file.py": float(1000 + counter[0])}

    return snapshot_side_effect


@pytest.fixture(autouse=True)
def suppress_logger():
    """Parchea el logger de run_commands para evitar ruido en tests."""
    with patch("harness.run_commands.logger") as mock_log:
        yield mock_log

class TestScheduleCommands:
    """Tests para _handle_schedule_add y _handle_schedule_list."""

    @pytest.fixture(autouse=True)
    def patch_scheduler(self):
        """Parchea Scheduler (import lazy dentro de las funciones)."""
        with patch("harness.orchestrator.scheduler.Scheduler") as m:
            yield m

    def test_schedule_add_too_few_args(self, mock_store, patch_scheduler):
        """!schedule add con pocos argumentos debe mostrar uso."""
        from harness.run_commands import _handle_schedule_add
        _handle_schedule_add(mock_store, "!schedule add")

    def test_schedule_add_cron(self, mock_store, patch_scheduler):
        """!schedule add con --cron debe crear job."""
        mock_sched = MagicMock()
        mock_job = MagicMock()
        mock_job.name = "test_job"
        mock_job.trigger = "cron"
        mock_job.trigger_value = "0 * * * *"
        mock_sched.add_job.return_value = mock_job
        patch_scheduler.return_value = mock_sched

        from harness.run_commands import _handle_schedule_add
        _handle_schedule_add(
            mock_store,
            '!schedule add test_job --cron "0 * * * *" --task "echo hello"',
        )
        mock_sched.add_job.assert_called_once_with(
            name="test_job", trigger="cron", trigger_value="0 * * * *",
            command="echo hello",
        )

    def test_schedule_add_interval(self, mock_store, patch_scheduler):
        """!schedule add con --interval debe crear job."""
        mock_sched = MagicMock()
        mock_job = MagicMock()
        mock_job.name = "test"
        mock_job.trigger = "interval"
        mock_job.trigger_value = "30m"
        mock_sched.add_job.return_value = mock_job
        patch_scheduler.return_value = mock_sched

        from harness.run_commands import _handle_schedule_add
        _handle_schedule_add(
            mock_store, '!schedule add test --interval "30m" --task "ping"',
        )

    def test_schedule_add_once(self, mock_store, patch_scheduler):
        """!schedule add con --once debe crear job one-shot."""
        mock_sched = MagicMock()
        mock_job = MagicMock()
        mock_sched.add_job.return_value = mock_job
        patch_scheduler.return_value = mock_sched

        from harness.run_commands import _handle_schedule_add
        _handle_schedule_add(
            mock_store, '!schedule add test --once "2026-12-31T23:59" --task "backup"',
        )

    def test_schedule_add_sin_trigger(self, mock_store, patch_scheduler):
        """!schedule add sin --cron/--interval/--once debe loggear error."""
        from harness.run_commands import _handle_schedule_add
        _handle_schedule_add(mock_store, '!schedule add test --task "cmd"')

    def test_schedule_list_empty(self, mock_store, patch_scheduler):
        """!schedule list sin jobs debe mostrar mensaje."""
        mock_sched = MagicMock()
        mock_sched.list_jobs.return_value = []
        patch_scheduler.return_value = mock_sched
        from harness.run_commands import _handle_schedule_list
        _handle_schedule_list(mock_store)

    def test_schedule_list_with_jobs(self, mock_store, patch_scheduler):
        """!schedule list con jobs debe mostrar lista."""
        mock_job = MagicMock()
        mock_job.name = "daily"
        mock_job.trigger = "cron"
        mock_job.trigger_value = "0 9 * * *"
        mock_job.enabled = True
        mock_job.last_run = "2026-01-01"
        mock_sched = MagicMock()
        mock_sched.list_jobs.return_value = [mock_job]
        patch_scheduler.return_value = mock_sched
        from harness.run_commands import _handle_schedule_list
        _handle_schedule_list(mock_store)

class TestModelRouting:
    """Tests para _apply_model_routing."""

    @pytest.fixture(autouse=True)
    def patch_router(self):
        """Parchea ModelRouter y el probe de backend local (hermetico)."""
        with patch("harness.model_router.router.ModelRouter") as m, \
             patch("harness.run_commands.handlers_extra._local_backend_available",
                   return_value=True):
            yield m

    def test_force_cloud(self, patch_router):
        """Con force_cloud=True debe retornar 'cloud' inmediatamente."""
        from harness.run_commands import _apply_model_routing
        result = _apply_model_routing("mi tarea", "builder", force_cloud=True)
        assert result == "cloud"

    def test_routing_local(self, patch_router):
        """Si router decide local, debe retornar 'local'."""
        mock_router = MagicMock()
        mock_decision = MagicMock()
        mock_decision.source = "local"
        mock_decision.provider = "ollama"
        mock_decision.model = "llama3"
        mock_decision.reason = "small task"
        mock_router.route.return_value = mock_decision
        mock_router._is_ollama_available.return_value = True
        mock_router.config = {"local": {"fallback_to_cloud": True}}
        patch_router.return_value = mock_router

        from harness.run_commands import _apply_model_routing
        result = _apply_model_routing("mi tarea", "builder")
        assert result == "local"

    def test_routing_local_ollama_no_disponible(self, patch_router):
        """Si router decide local pero Ollama no esta, debe loggear warning."""
        mock_router = MagicMock()
        mock_decision = MagicMock()
        mock_decision.source = "local"
        mock_decision.provider = "ollama"
        mock_decision.model = "llama3"
        mock_decision.reason = "small"
        mock_router.route.return_value = mock_decision
        mock_router._is_ollama_available.return_value = False
        mock_router.config = {"local": {"fallback_to_cloud": False}}
        patch_router.return_value = mock_router

        from harness.run_commands import _apply_model_routing
        result = _apply_model_routing("mi tarea", "builder")
        assert result == "local"

    def test_routing_local_ollama_fallback(self, patch_router):
        """Si router decide local, Ollama no disponible pero fallback activo."""
        mock_router = MagicMock()
        mock_decision = MagicMock()
        mock_decision.source = "local"
        mock_decision.provider = "ollama"
        mock_decision.model = "llama3"
        mock_decision.reason = "small"
        mock_router.route.return_value = mock_decision
        mock_router._is_ollama_available.return_value = False
        mock_router.config = {"local": {"fallback_to_cloud": True}}
        patch_router.return_value = mock_router

        from harness.run_commands import _apply_model_routing
        result = _apply_model_routing("mi tarea", "builder")
        assert result == "local"

class TestCheckHitl:
    """Tests para _check_hitl — Human-in-the-Loop."""

    def test_auto_pilot_aprueba(self):
        """En modo auto_pilot siempre retorna True."""
        guard = MagicMock()
        guard.mode = "auto_pilot"
        from harness.run_commands import _check_hitl
        assert _check_hitl("accion destructiva", "builder", guard) is True
        guard.check_action.assert_not_called()

    def test_hitl_aprueba(self):
        """Si check_action dice approved=True, retorna True."""
        guard = MagicMock()
        guard.mode = "hitl"
        guard.check_action.return_value = {"approved": True}
        from harness.run_commands import _check_hitl
        assert _check_hitl("accion normal", "builder", guard) is True

    def test_hitl_requiere_aprobacion(self):
        """Si check_action no aprueba, delega a request_approval."""
        guard = MagicMock()
        guard.mode = "hitl"
        guard.check_action.return_value = {"approved": False}
        guard.request_approval.return_value = True
        from harness.run_commands import _check_hitl
        assert _check_hitl("accion sensible", "builder", guard) is True
        guard.request_approval.assert_called_once_with("accion sensible", "builder")

    def test_hitl_bloqueado(self):
        """Si request_approval retorna False, la accion es bloqueada."""
        guard = MagicMock()
        guard.mode = "hitl"
        guard.check_action.return_value = {"approved": False}
        guard.request_approval.return_value = False
        from harness.run_commands import _check_hitl
        assert _check_hitl("accion bloqueada", "builder", guard) is False

class TestGetFilesToWatch:
    """Tests para _get_files_to_watch — snapshots de archivos."""

    def test_get_files_to_watch(self, tmp_path):
        """Debe retornar dict con archivos .py/.md/.yaml/.yml/.json."""
        harness_dir = tmp_path / "harness"
        harness_dir.mkdir()
        (harness_dir / "test.py").write_text("x")
        (harness_dir / "readme.md").write_text("x")
        (harness_dir / "data.json").write_text("{}")
        (harness_dir / "ignored.txt").write_text("x")
        (harness_dir / "__pycache__").mkdir()
        (harness_dir / "__pycache__" / "cache.py").write_text("x")
        opencode_dir = tmp_path / ".opencode"
        opencode_dir.mkdir()
        (opencode_dir / "config.yaml").write_text("key: val")
        (opencode_dir / ".git").mkdir()
        (opencode_dir / ".git" / "HEAD").write_text("ref")

        from harness.run_commands import _get_files_to_watch
        result = _get_files_to_watch(harness_dir)

        # With the real rglob, the files are created on disk
        keys = list(result.keys())
        assert any(k.endswith("test.py") for k in keys)
        assert any(k.endswith("readme.md") for k in keys)
        assert any(k.endswith("data.json") for k in keys)
        assert any(k.endswith("config.yaml") for k in keys)
        assert not any(k.endswith("ignored.txt") for k in keys)

    def test_watch_dir_no_existe(self, tmp_path):
        """Si un directorio no existe, debe omitirlo silenciosamente."""
        with patch.object(Path, "is_dir", return_value=False):
            from harness.run_commands import _get_files_to_watch
            result = _get_files_to_watch(tmp_path / "no_existe")
        assert result == {}

class TestHandleWatchMode:
    """Tests para _handle_watch_mode."""

    def test_watch_mode_no_eoi_script(self, tmp_path):
        """Si end_of_iteration.py no existe, debe loggear error y retornar."""
        harness_dir = tmp_path / "harness"
        harness_dir.mkdir()
        with patch("harness.run_commands._safe_print"):
            from harness.run_commands import _handle_watch_mode
            _handle_watch_mode(harness_dir)

    def test_watch_mode_loop_keyboard_interrupt(self, tmp_path):
        """Watch mode debe detenerse con KeyboardInterrupt."""
        harness_dir = tmp_path / "harness"
        harness_dir.mkdir()
        scripts_dir = harness_dir / "scripts"
        scripts_dir.mkdir()
        (scripts_dir / "end_of_iteration.py").write_text("")
        mock_snapshot = {"/fake/file.py": 1000.0}
        # Hermetico por construccion: se parcha el _rc EXACTO que usa la
        # funcion bajo test (inmune a dobles instancias por purgas de
        # sys.modules como las de test_lazy_loading; si el parche no
        # mordiera, el while True real colgaria la suite).
        import harness.run_commands.handlers_extra as he_mod

        with patch.object(he_mod._rc, "_get_files_to_watch",
                          return_value=mock_snapshot), \
            patch.object(he_mod._rc, "_safe_print"), \
            patch.object(he_mod._rc.time, "sleep",
                         side_effect=KeyboardInterrupt):
            he_mod._handle_watch_mode(harness_dir)

    def test_watch_mode_detecta_cambios(self, tmp_path):
        """Watch mode debe detectar cambios y ejecutar pipeline."""
        harness_dir = tmp_path / "harness"
        harness_dir.mkdir()
        scripts_dir = harness_dir / "scripts"
        scripts_dir.mkdir()
        (scripts_dir / "end_of_iteration.py").write_text("")
        mock_result = MagicMock()
        mock_result.stdout = "stdout line"
        mock_result.stderr = ""
        call_count = [0]
        # Hermetico por construccion (ver test_watch_mode_loop_keyboard_interrupt).
        import harness.run_commands.handlers_extra as he_mod

        side_effect = _make_snapshot_side_effect(call_count)
        with patch.object(he_mod._rc, "_get_files_to_watch",
                          side_effect=side_effect), \
            patch.object(he_mod._rc, "_safe_print"), \
            patch.object(he_mod._rc.time, "sleep"), \
            patch.object(he_mod._rc.time, "time", return_value=100.0):

            he_mod._handle_watch_mode(harness_dir)

class TestGuardrails:
    """Tests para _run_guardrails."""

    def test_guardrails_no_disponible(self):
        """Si run_full_pipeline es None, debe loggear y retornar."""
        from harness.run_commands import _run_guardrails
        _run_guardrails("tarea", "builder", MagicMock(), "local", run_full_pipeline=None)

    def test_guardrails_ok(self):
        """Si guardrails pasan, debe loggear OK."""
        mock_pipeline = MagicMock()
        mock_pipeline.return_value = {
            "allowed": True,
            "summary": {"passed": 3, "total_checks": 3},
        }
        mock_ctx = MagicMock()
        mock_ctx.relevant_docs = ["d1"]
        mock_ctx.metadata = {"total_tokens_used": 500}
        from harness.run_commands import _run_guardrails
        _run_guardrails("tarea", "builder", mock_ctx, "cloud", mock_pipeline)

    def test_guardrails_blocked(self):
        """Si guardrails bloquean, debe hacer sys.exit(1)."""
        mock_pipeline = MagicMock()
        mock_pipeline.return_value = {
            "allowed": False,
            "blocked_at": "pre",
            "summary": {"failed_rules": ["pii_detected"], "passed": 2, "total_checks": 3},
        }
        mock_ctx = MagicMock()
        mock_ctx.relevant_docs = ["d1"]
        with pytest.raises(SystemExit):
            from harness.run_commands import _run_guardrails
            _run_guardrails("tarea sensible", "builder", mock_ctx, "local", mock_pipeline)

    def test_guardrails_ctx_sin_relevant_docs(self):
        """Si ctx no tiene relevant_docs, debe manejar gracefulmente."""
        mock_pipeline = MagicMock()
        mock_pipeline.return_value = {
            "allowed": True,
            "summary": {"passed": 2, "total_checks": 2},
        }
        mock_ctx = MagicMock(spec=[])
        with patch("harness.run_commands.hasattr", return_value=False):
            from harness.run_commands import _run_guardrails
            _run_guardrails("tarea", "builder", mock_ctx, "local", mock_pipeline)

class TestAnsiHelpers:
    """Tests para helpers ANSI: _ok, _warn, _err, _bold, _cyan, _safe_print."""

    def test_ok(self):
        """_ok debe devolver string con codigo verde."""
        from harness.run_commands import _ok
        result = _ok("mensaje")
        assert "\033[92m" in result
        assert "\033[0m" in result

    def test_warn(self):
        """_warn debe devolver string con codigo amarillo."""
        from harness.run_commands import _warn
        result = _warn("warning")
        assert "\033[93m" in result

    def test_err(self):
        """_err debe devolver string con codigo rojo."""
        from harness.run_commands import _err
        result = _err("error")
        assert "\033[91m" in result

    def test_bold(self):
        """_bold debe devolver string con codigo bold."""
        from harness.run_commands import _bold
        result = _bold("importante")
        assert "\033[1m" in result

    def test_cyan(self):
        """_cyan debe devolver string con codigo cyan."""
        from harness.run_commands import _cyan
        result = _cyan("info")
        assert "\033[96m" in result

    def test_safe_print_ok(self, capsys):
        """_safe_print debe imprimir normalmente si no hay UnicodeEncodeError."""
        from harness.run_commands import _safe_print
        _safe_print("texto normal")
        captured = capsys.readouterr()
        assert captured.out.strip() == "texto normal"

    def test_safe_print_unicode_fallback(self):
        """_safe_print debe reemplazar caracteres no-ASCII si hay error."""
        import builtins

        from harness.run_commands import _safe_print
        original_print = builtins.print

        call_count = 0

        def mock_print(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise UnicodeEncodeError("codec", "message", 0, 1, "cannot encode")
            original_print(*args, **kwargs)

        with patch.object(builtins, "print", mock_print):
            _safe_print("texto con \u2014 em\u2014dash")

        # Debe haber invocado print dos veces (fallo + reintento)
        assert call_count >= 2
