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

@pytest.fixture(autouse=True)
def suppress_logger():
    """Parchea el logger de run_commands para evitar ruido en tests."""
    with patch("harness.run_commands.logger") as mock_log:
        yield mock_log

class TestRagCommands:
    """Tests para comandos RAG: _handle_rag_ingest, _handle_rag_stats."""

    @pytest.fixture(autouse=True)
    def patch_ingest(self):
        """Parchea ingest_project_directory (import lazy dentro de la funcion)."""
        with patch("harness.memory_rag.doc_ingester.ingest_project_directory") as m:
            yield m

    def test_rag_ingest_default(self, mock_store, patch_ingest):
        """!rag ingest sin flags debe ingestar desde project root."""
        patch_ingest.return_value = {"files_processed": 10, "chunks_inserted": 200, "errors": 0}
        from harness.run_commands import _handle_rag_ingest
        _handle_rag_ingest(mock_store, "!rag ingest")

    def test_rag_ingest_with_dir(self, mock_store, patch_ingest, tmp_path):
        """!rag ingest --dir <path> debe ingestar directorio especifico."""
        d = tmp_path / "mi_codigo"
        d.mkdir()
        (d / "test.py").write_text("print('hello')")
        patch_ingest.return_value = {"files_processed": 1, "chunks_inserted": 5, "errors": 0}
        from harness.run_commands import _handle_rag_ingest
        _handle_rag_ingest(mock_store, f"!rag ingest --dir {d}")

    def test_rag_ingest_dir_no_existe(self, mock_store, patch_ingest):
        """!rag ingest --dir <path> con directorio inexistente debe loggear warning."""
        from harness.run_commands import _handle_rag_ingest
        _handle_rag_ingest(mock_store, "!rag ingest --dir /no/existe")

    def test_rag_ingest_error(self, mock_store, patch_ingest):
        """Si ingest_project_directory lanza excepcion, debe loggear error."""
        patch_ingest.side_effect = Exception("Fallo de red")
        from harness.run_commands import _handle_rag_ingest
        _handle_rag_ingest(mock_store, "!rag ingest")

    def test_rag_ingest_con_errores_en_stats(self, mock_store, patch_ingest):
        """Debe loggear warning si stats contiene errores."""
        patch_ingest.return_value = {"files_processed": 5, "chunks_inserted": 20, "errors": 2}
        from harness.run_commands import _handle_rag_ingest
        _handle_rag_ingest(mock_store, "!rag ingest")

    def test_rag_stats_con_chunks(self, mock_store):
        """!rag stats debe mostrar stats si coleccion existe."""
        mock_store.list_collections.return_value = ["rag_chunks"]
        mock_store.get_collection_stats.return_value = {"item_count": 150, "last_updated": "2026-01-01"}
        from harness.run_commands import _handle_rag_stats
        _handle_rag_stats(mock_store)

    def test_rag_stats_sin_chunks(self, mock_store):
        """!rag stats debe indicar que coleccion no existe."""
        mock_store.list_collections.return_value = ["other"]
        from harness.run_commands import _handle_rag_stats
        _handle_rag_stats(mock_store)

    def test_rag_stats_error_get_stats(self, mock_store):
        """Si get_collection_stats lanza excepcion, debe loggear."""
        mock_store.list_collections.return_value = ["rag_chunks"]
        mock_store.get_collection_stats.side_effect = Exception("DB error")
        from harness.run_commands import _handle_rag_stats
        _handle_rag_stats(mock_store)

class TestDbCommands:
    """Tests para comandos DB: migrate, list-imports, stats, rollback."""

    @pytest.fixture(autouse=True)
    def patch_migrator(self):
        """Parchea DBMigrator (import lazy dentro de las funciones)."""
        with patch("harness.db.migrate_db.DBMigrator") as m:
            yield m

    def test_db_migrate_sin_path_con_imports(self, mock_store, patch_migrator):
        """!db migrate sin --path debe escanear imports y migrar todos."""
        mock_migrator = MagicMock()
        mock_migrator.scan_imports.return_value = [
            {"name": "db1", "path": "/tmp/db1", "collections": ["a"], "estimated_size_human": "1MB"},
        ]
        mock_migrator.migrate.return_value = {
            "migrated_collections": ["a"], "created": [], "skipped": [], "errors": [],
            "backup_path": "/backup",
        }
        patch_migrator.return_value = mock_migrator
        from harness.run_commands import _handle_db_migrate
        _handle_db_migrate(mock_store, "!db migrate")

    def test_db_migrate_sin_imports(self, mock_store, patch_migrator):
        """!db migrate sin imports debe loggear que no hay bases."""
        mock_migrator = MagicMock()
        mock_migrator.scan_imports.return_value = []
        patch_migrator.return_value = mock_migrator
        from harness.run_commands import _handle_db_migrate
        _handle_db_migrate(mock_store, "!db migrate")

    def test_db_migrate_con_path(self, mock_store, patch_migrator):
        """!db migrate --path <ruta> debe migrar ruta especifica."""
        mock_migrator = MagicMock()
        mock_migrator.migrate.return_value = {
            "migrated_collections": ["a"], "created": ["b"], "skipped": [], "errors": [],
        }
        patch_migrator.return_value = mock_migrator
        from harness.run_commands import _handle_db_migrate
        _handle_db_migrate(mock_store, "!db migrate --path /custom/path")

    def test_db_migrate_path_sin_valor(self, mock_store, patch_migrator):
        """!db migrate --path sin valor debe loggear error."""
        from harness.run_commands import _handle_db_migrate
        _handle_db_migrate(mock_store, "!db migrate --path")

    def test_db_list_imports_vacio(self, patch_migrator):
        """!db list-imports sin imports debe loggear mensaje."""
        mock_migrator = MagicMock()
        mock_migrator.scan_imports.return_value = []
        patch_migrator.return_value = mock_migrator
        from harness.run_commands import _handle_db_list_imports
        _handle_db_list_imports()

    def test_db_list_imports_con_datos(self, patch_migrator):
        """!db list-imports con imports debe mostrar lista."""
        mock_migrator = MagicMock()
        mock_migrator.scan_imports.return_value = [
            {"name": "db1", "collections": ["a", "b"], "estimated_size_human": "2MB"},
        ]
        patch_migrator.return_value = mock_migrator
        from harness.run_commands import _handle_db_list_imports
        _handle_db_list_imports()

    def test_db_stats(self, mock_store, patch_migrator):
        """!db stats usa el store RuscaDB activo (no el migrador legado)."""
        mock_store.list_collections.return_value = ["docs", "code"]
        mock_store.get_collection_stats.side_effect = [
            {"item_count": 50},
            {"item_count": 10},
        ]
        mock_store.current_lsn.return_value = 42
        mock_store.query_cache_stats.return_value = {"hits": 3, "misses": 1}
        from harness.run_commands import _handle_db_stats
        _handle_db_stats(mock_store)
        assert mock_store.get_collection_stats.call_count == 2
        mock_store.current_lsn.assert_called_once()
        patch_migrator.assert_not_called()

    def test_db_rollback_ok(self, patch_migrator):
        """!db rollback con ruta valida debe restaurar."""
        mock_migrator = MagicMock()
        mock_migrator.rollback.return_value = True
        patch_migrator.return_value = mock_migrator
        from harness.run_commands import _handle_db_rollback
        _handle_db_rollback("!db rollback /backups/2026-01-01")

    def test_db_rollback_fail(self, patch_migrator):
        """!db rollback con error debe loggear fallo."""
        mock_migrator = MagicMock()
        mock_migrator.rollback.return_value = False
        patch_migrator.return_value = mock_migrator
        from harness.run_commands import _handle_db_rollback
        _handle_db_rollback("!db rollback /bad/backup")

    def test_db_rollback_sin_args(self, patch_migrator):
        """!db rollback sin argumentos debe mostrar uso."""
        from harness.run_commands import _handle_db_rollback
        _handle_db_rollback("!db rollback")

class TestIterationFlags:
    """Tests para _parse_iteration_flags — parsing de flags de iteracion."""

    def test_no_flags(self):
        """Sin flags todos los valores deben ser False."""
        from harness.run_commands import _parse_iteration_flags
        flags = _parse_iteration_flags("!iteration end")
        assert flags == {"skip_bugs": False, "skip_sec": False, "skip_docs": False,
                         "dry_run": False, "quick": False, "auto": False}

    def test_all_flags(self):
        """Con todos los flags presentes deben ser True."""
        from harness.run_commands import _parse_iteration_flags
        cmd = "!iteration end --dry-run --skip-bugs --skip-sec --skip-docs --quick --auto"
        flags = _parse_iteration_flags(cmd)
        assert all(flags.values())

    def test_dry_run_only(self):
        """Solo --dry-run debe ser True."""
        from harness.run_commands import _parse_iteration_flags
        flags = _parse_iteration_flags("!iteration end --dry-run")
        assert flags["dry_run"] is True
        assert flags["skip_bugs"] is False

    def test_skip_combinations(self):
        """Combinacion parcial de flags skip."""
        from harness.run_commands import _parse_iteration_flags
        flags = _parse_iteration_flags("!iteration end --skip-bugs --skip-docs")
        assert flags["skip_bugs"] is True
        assert flags["skip_sec"] is False
        assert flags["skip_docs"] is True

class TestIterationEnd:
    """Tests para _handle_iteration_end."""

    @pytest.fixture(autouse=True)
    def patch_end_iter(self):
        """Parchea run_pipeline importado dentro de la funcion."""
        with patch("harness.scripts.end_of_iteration.run_pipeline") as m:
            yield m

    def test_iteration_end_basic(self, patch_end_iter):
        """!iteration end debe ejecutar pipeline completo."""
        with patch("harness.run_commands.sys.path"):
            from harness.run_commands import _handle_iteration_end
            _handle_iteration_end("!iteration end", Path("/fake/harness"))
        patch_end_iter.assert_called_once_with(
            skip_bugs=False, skip_security=False, skip_docs=False, dry_run=False,
        )

    def test_iteration_end_dry_run(self, patch_end_iter):
        """!iteration end --dry-run debe pasar dry_run=True."""
        with patch("harness.run_commands.sys.path"):
            from harness.run_commands import _handle_iteration_end
            _handle_iteration_end("!iteration end --dry-run", Path("/fake/harness"))
        patch_end_iter.assert_called_once_with(
            skip_bugs=False, skip_security=False, skip_docs=False, dry_run=True,
        )

    def test_iteration_end_skip_flags(self, patch_end_iter):
        """!iteration end con flags skip debe pasarlos correctamente."""
        with patch("harness.run_commands.sys.path"):
            from harness.run_commands import _handle_iteration_end
            cmd = "!iteration end --skip-bugs --skip-sec --skip-docs"
            _handle_iteration_end(cmd, Path("/fake/harness"))
        patch_end_iter.assert_called_once_with(
            skip_bugs=True, skip_security=True, skip_docs=True, dry_run=False,
        )

    def test_iteration_end_quick_redirect(self):
        """!iteration end --quick debe redirigir a _handle_iteration_quick (DI)."""
        from harness.run_commands import _handle_iteration_end

        calls: list[str] = []

        def fake_quick(cmd: str, root) -> None:
            calls.append(cmd)

        _handle_iteration_end(
            "!iteration end --quick", Path("/fake/harness"), quick_fn=fake_quick
        )
        assert calls == ["!iteration end --quick"]

    def test_iteration_end_auto_redirect(self):
        """!iteration end --auto debe redirigir a _handle_iteration_auto (DI)."""
        from harness.run_commands import _handle_iteration_end

        calls: list[str] = []

        def fake_auto(cmd: str, root) -> None:
            calls.append(cmd)

        _handle_iteration_end(
            "!iteration end --auto", Path("/fake/harness"), auto_fn=fake_auto
        )
        assert calls == ["!iteration end --auto"]

class TestIterationQuick:
    """Tests para _handle_iteration_quick."""

    def test_quick_pipeline(self):
        """!iteration quick debe ejecutar run_quick_pipeline."""
        with patch("harness.scripts.end_of_iteration.run_quick_pipeline") as mock_fn, \
             patch("harness.run_commands.sys.path"):
            from harness.run_commands import _handle_iteration_quick
            _handle_iteration_quick("!iteration quick", Path("/fake/harness"))
        mock_fn.assert_called_once()

class TestIterationAuto:
    """Tests para _handle_iteration_auto."""

    def test_auto_pipeline(self):
        """!iteration auto debe ejecutar run_auto_pipeline."""
        with patch("harness.scripts.end_of_iteration.run_auto_pipeline") as mock_fn, \
             patch("harness.run_commands.sys.path"):
            from harness.run_commands import _handle_iteration_auto
            _handle_iteration_auto("!iteration auto", Path("/fake/harness"))
        mock_fn.assert_called_once()

class TestIterationReport:
    """Tests para _handle_iteration_report."""

    def test_report(self):
        """!iteration report debe llamar a print_last_report."""
        with patch("harness.scripts.end_of_iteration.print_last_report") as mock_fn:
            from harness.run_commands import _handle_iteration_report
            _handle_iteration_report()
        mock_fn.assert_called_once()

class TestIterationHistory:
    """Tests para _handle_iteration_history."""

    def test_history_default(self):
        """!iteration history debe mostrar ultimas 10."""
        with patch("harness.scripts.end_of_iteration.show_iteration_history") as mock_fn:
            from harness.run_commands import _handle_iteration_history
            _handle_iteration_history("!iteration history")
        mock_fn.assert_called_once_with(limit=10)

    def test_history_all(self):
        """!iteration history --all debe mostrar todas."""
        with patch("harness.scripts.end_of_iteration.show_iteration_history") as mock_fn:
            from harness.run_commands import _handle_iteration_history
            _handle_iteration_history("!iteration history --all")
        mock_fn.assert_called_once_with(limit=0)

class TestIterationDiff:
    """Tests para _handle_iteration_diff."""

    def test_diff_default(self):
        """!iteration diff debe mostrar la ultima (n=1)."""
        with patch("harness.scripts.end_of_iteration.show_iteration_diff") as mock_fn:
            from harness.run_commands import _handle_iteration_diff
            _handle_iteration_diff("!iteration diff")
        mock_fn.assert_called_once_with(n=1)

    def test_diff_last(self):
        """!iteration diff --last debe mostrar la ultima."""
        with patch("harness.scripts.end_of_iteration.show_iteration_diff") as mock_fn:
            from harness.run_commands import _handle_iteration_diff
            _handle_iteration_diff("!iteration diff --last")
        mock_fn.assert_called_once_with(n=1)

    def test_diff_n(self):
        """!iteration diff --n 3 debe mostrar la antepenultima."""
        with patch("harness.scripts.end_of_iteration.show_iteration_diff") as mock_fn:
            from harness.run_commands import _handle_iteration_diff
            _handle_iteration_diff("!iteration diff --n 3")
        mock_fn.assert_called_once_with(n=3)

    def test_diff_n_invalido(self):
        """!iteration diff --n con valor invalido debe usar default 1."""
        with patch("harness.scripts.end_of_iteration.show_iteration_diff") as mock_fn:
            from harness.run_commands import _handle_iteration_diff
            _handle_iteration_diff("!iteration diff --n abc")
        mock_fn.assert_called_once_with(n=1)

    def test_diff_n_cero(self):
        """!iteration diff --n 0 debe usar max(1, 0) = 1."""
        with patch("harness.scripts.end_of_iteration.show_iteration_diff") as mock_fn:
            from harness.run_commands import _handle_iteration_diff
            _handle_iteration_diff("!iteration diff --n 0")
        mock_fn.assert_called_once_with(n=1)

class TestHooksCommands:
    """Tests para comandos hooks: install, uninstall, status."""

    def test_hooks_install(self):
        """!hooks install debe llamar a install_hook."""
        with patch("harness.scripts.install_hooks.install_hook") as mock_fn:
            from harness.run_commands import _handle_hooks_install
            _handle_hooks_install()
        mock_fn.assert_called_once()

    def test_hooks_uninstall(self):
        """!hooks uninstall debe llamar a uninstall_hook."""
        with patch("harness.scripts.install_hooks.uninstall_hook") as mock_fn:
            from harness.run_commands import _handle_hooks_uninstall
            _handle_hooks_uninstall()
        mock_fn.assert_called_once()

    def test_hooks_status(self):
        """!hooks status debe llamar a show_status."""
        with patch("harness.scripts.install_hooks.show_status") as mock_fn:
            from harness.run_commands import _handle_hooks_status
            _handle_hooks_status()
        mock_fn.assert_called_once()

class TestMcpCommands:
    """Tests para comandos !mcp: list, for, skill (catalogo de herramientas)."""

    def test_mcp_list_dispatches(self):
        """!mcp list despacha al handler _handle_mcp_list."""
        with patch("harness.run_commands._handle_mcp_list") as mock_fn:
            from harness.run_commands import run_command
            run_command("!mcp list")
        mock_fn.assert_called_once()

    def test_mcp_for_passes_task(self):
        """!mcp for <tarea> despacha el handler con la tarea."""
        with patch("harness.run_commands._handle_mcp_for") as mock_fn:
            from harness.run_commands import run_command
            run_command("!mcp for haz scraping de la web")
        mock_fn.assert_called_once()
        assert "scraping" in mock_fn.call_args[0][0]

    def test_mcp_skill_passes_skill(self):
        """!mcp skill <nombre> despacha el handler con la skill."""
        with patch("harness.run_commands._handle_mcp_skill") as mock_fn:
            from harness.run_commands import run_command
            run_command("!mcp skill reverse-engineering")
        mock_fn.assert_called_once()
        assert "reverse-engineering" in mock_fn.call_args[0][0]

    def test_mcp_for_real_handler_resolves_tools(self):
        """El handler real resuelve herramientas del catalogo (sin lanzar)."""
        from harness.run_commands import _handle_mcp_for
        _handle_mcp_for("!mcp for haz ingenieria inversa del binario")

class TestEvolveCommands:
    """Tests para _handle_evolve_mutate."""

    @pytest.fixture(autouse=True)
    def patch_evolver(self):
        """Parchea PromptEvolver (import lazy dentro de la funcion)."""
        with patch("harness.evolve_loop.prompt_evolver.PromptEvolver") as m:
            yield m

    def test_evolve_mutate_too_few_args(self, mock_store, patch_evolver):
        """!evolve mutate sin suficientes argumentos debe mostrar uso."""
        from harness.run_commands import _handle_evolve_mutate
        _handle_evolve_mutate(mock_store, "!evolve mutate")

    def test_evolve_mutate_agent_not_found(self, mock_store, patch_evolver):
        """!evolve mutate con agente inexistente debe loggear error."""
        with patch.object(Path, "exists", return_value=False):
            from harness.run_commands import _handle_evolve_mutate
            _handle_evolve_mutate(mock_store, '!evolve mutate @ghost "tarea"')

    def test_evolve_mutate_no_mutants(self, mock_store, patch_evolver):
        """Si mutate_prompt no genera mutantes, debe loggear."""
        mock_evolver = MagicMock()
        mock_evolver.mutate_prompt.return_value = []
        patch_evolver.return_value = mock_evolver
        with patch.object(Path, "exists", return_value=True):
            from harness.run_commands import _handle_evolve_mutate
            _handle_evolve_mutate(mock_store, '!evolve mutate @builder "mejora"')

    def test_evolve_mutate_full_flow(self, mock_store, patch_evolver):
        """Flujo completo de evolucion con mutantes y promocion."""
        mock_evolver = MagicMock()
        mock_evolver.mutate_prompt.return_value = ["mutant_v1.md"]
        mock_evolver.evaluate_mutants.return_value = {
            "original": {"score": 50, "tokens": 100, "success": True, "time": 1.0},
            "mutant_v1.md": {"score": 85, "tokens": 120, "success": True, "time": 1.5},
        }
        mock_evolver.promote_winner.return_value = True
        patch_evolver.return_value = mock_evolver
        with patch.object(Path, "exists", return_value=True):
            from harness.run_commands import _handle_evolve_mutate
            _handle_evolve_mutate(mock_store, '!evolve mutate @builder "mejora"')
        mock_evolver.promote_winner.assert_called_once()

    def test_evolve_mutate_original_wins(self, mock_store, patch_evolver):
        """Si el original tiene mejor score, no debe promover."""
        mock_evolver = MagicMock()
        mock_evolver.mutate_prompt.return_value = ["mutant_v1.md"]
        mock_evolver.evaluate_mutants.return_value = {
            "original": {"score": 90, "tokens": 100, "success": True, "time": 1.0},
            "mutant_v1.md": {"score": 50, "tokens": 120, "success": True, "time": 1.5},
        }
        patch_evolver.return_value = mock_evolver
        with patch.object(Path, "exists", return_value=True):
            from harness.run_commands import _handle_evolve_mutate
            _handle_evolve_mutate(mock_store, '!evolve mutate @builder "mejora"')
        mock_evolver.promote_winner.assert_not_called()
