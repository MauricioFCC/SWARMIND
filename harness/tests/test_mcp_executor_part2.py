"""
Tests para MCPExecutor — cobertura completa de mcp_executor.py.

Cubre:
- Inicialización del executor (default_timeout, allowed_commands, workdir)
- Resolución de comandos (_resolve_command: pytest, python, shell, echo, unknown)
- Ejecución de subprocesos (_run_subprocess: éxito, timeout, FileNotFoundError, excepción)
- Ejecución pública (execute_tool: comando permitido/no permitido, tool desconocida)
- Validación de esquemas (validate_output: tipos, keys requeridas, propiedades anidadas)
- run_test (pytest, python, limpieza temp files)
- Logging (get_execution_log, clear_log)
- Edge cases (código vacío, comandos inválidos, resultados nulos)
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from harness.tools_sandbox.mcp_executor import (
    MCPExecutor,
    SandboxResult,
)


@pytest.fixture
def real_tmp_dir(tmp_path: Path) -> Path:
    """Crea un directorio temporal real para tests de run_test."""
    d = tmp_path / "mcp_sandbox_real"
    d.mkdir(parents=True, exist_ok=True)
    return d

@pytest.fixture
def executor() -> MCPExecutor:
    """Fixture: MCPExecutor con valores por defecto."""
    return MCPExecutor()

@pytest.fixture
def executor_with_allowed() -> MCPExecutor:
    """Fixture: MCPExecutor con lista de comandos permitidos."""
    return MCPExecutor(allowed_commands=["pytest", "echo"])

class TestValidateOutput:
    """Tests del método validate_output."""

    def test_validates_type_string(self, executor: MCPExecutor) -> None:
        """validate_output debe validar tipo string."""
        valid, _msg = executor.validate_output("hello", {"type": "string"})
        assert valid is True

    def test_validates_type_mismatch(self, executor: MCPExecutor) -> None:
        """validate_output debe detectar tipo incorrecto."""
        valid, msg = executor.validate_output(123, {"type": "string"})
        assert valid is False
        assert "Expected type 'string'" in msg

    def test_validates_type_number(self, executor: MCPExecutor) -> None:
        """validate_output debe aceptar int o float para tipo 'number'."""
        assert executor.validate_output(42, {"type": "number"})[0] is True
        assert executor.validate_output(math.pi, {"type": "number"})[0] is True

    def test_validates_type_boolean(self, executor: MCPExecutor) -> None:
        """validate_output debe validar tipo boolean."""
        assert executor.validate_output(True, {"type": "boolean"})[0] is True
        assert executor.validate_output("yes", {"type": "boolean"})[0] is False

    def test_validates_type_list(self, executor: MCPExecutor) -> None:
        """validate_output debe validar tipo list/array."""
        assert executor.validate_output([1, 2], {"type": "list"})[0] is True
        assert executor.validate_output([1, 2], {"type": "array"})[0] is True

    def test_validates_type_dict(self, executor: MCPExecutor) -> None:
        """validate_output debe validar tipo dict/object."""
        assert executor.validate_output({"a": 1}, {"type": "dict"})[0] is True
        assert executor.validate_output({"a": 1}, {"type": "object"})[0] is True

    def test_validates_type_null(self, executor: MCPExecutor) -> None:
        """validate_output debe validar tipo null."""
        assert executor.validate_output(None, {"type": "null"})[0] is True
        assert executor.validate_output(0, {"type": "null"})[0] is False

    def test_validates_type_any(self, executor: MCPExecutor) -> None:
        """validate_output con tipo 'any' debe aceptar cualquier valor."""
        assert executor.validate_output("cualquier", {"type": "any"})[0] is True
        assert executor.validate_output(42, {"type": "any"})[0] is True
        assert executor.validate_output(None, {"type": "any"})[0] is True

    def test_required_keys(self, executor: MCPExecutor) -> None:
        """validate_output debe detectar keys requeridas faltantes."""
        valid, msg = executor.validate_output(
            {"name": "test"}, {"type": "dict", "required": ["name", "version"]}
        )
        assert valid is False
        assert "Missing required keys" in msg

    def test_required_keys_present(self, executor: MCPExecutor) -> None:
        """validate_output debe pasar si todas las keys requeridas existen."""
        valid, _ = executor.validate_output(
            {"name": "test", "version": 1}, {"type": "dict", "required": ["name", "version"]}
        )
        assert valid is True

    def test_nested_properties(self, executor: MCPExecutor) -> None:
        """validate_output debe validar propiedades anidadas."""
        schema = {
            "type": "dict",
            "properties": {
                "data": {
                    "type": "list",
                }
            },
        }
        valid, _msg = executor.validate_output({"data": [1, 2]}, schema)
        assert valid is True

    def test_nested_properties_fail(self, executor: MCPExecutor) -> None:
        """validate_output debe fallar en propiedades anidadas inválidas."""
        schema = {
            "type": "dict",
            "properties": {
                "data": {
                    "type": "list",
                }
            },
        }
        valid, msg = executor.validate_output({"data": "not_a_list"}, schema)
        assert valid is False
        assert "Key 'data'" in msg

    def test_no_schema_type_skips_check(self, executor: MCPExecutor) -> None:
        """validate_output sin 'type' en schema debe saltar verificación de tipo."""
        valid, msg = executor.validate_output("anything", {})
        assert valid is True
        assert msg == "Validation passed."

    def test_empty_dict_valid(self, executor: MCPExecutor) -> None:
        """validate_output con dict vacío sin required debe pasar."""
        valid, _ = executor.validate_output({}, {"type": "dict"})
        assert valid is True

    def test_nested_required_in_property(self, executor: MCPExecutor) -> None:
        """validate_output debe verificar keys requeridas en sub-objetos."""
        schema = {
            "type": "dict",
            "properties": {
                "meta": {
                    "type": "dict",
                    "required": ["id"],
                }
            },
        }
        valid, msg = executor.validate_output({"meta": {"name": "x"}}, schema)
        assert valid is False
        assert "Key 'meta'" in msg

class TestRunTest:
    """Tests del método run_test."""

    def test_run_pytest(
        self, executor: MCPExecutor, real_tmp_dir: Path
    ) -> None:
        """run_test con test_type='pytest' debe escribir temp file y ejecutar pytest."""
        with patch.object(tempfile, "mkdtemp", return_value=str(real_tmp_dir)):
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("tests passed", "")
            mock_proc.returncode = 0

            with patch.object(subprocess, "Popen", return_value=mock_proc) as mock_popen:  # noqa: SIM117
                with patch("shutil.rmtree"):
                    result = executor.run_test("def test_foo(): pass", test_type="pytest")

        assert result.success is True
        call_args = mock_popen.call_args[0][0]
        assert call_args[0] == "pytest"

    def test_run_python(
        self, executor: MCPExecutor, real_tmp_dir: Path
    ) -> None:
        """run_test con test_type='python' debe ejecutar python script."""
        with patch.object(tempfile, "mkdtemp", return_value=str(real_tmp_dir)):
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("hello", "")
            mock_proc.returncode = 0

            with patch.object(subprocess, "Popen", return_value=mock_proc) as mock_popen:  # noqa: SIM117
                with patch("shutil.rmtree"):
                    result = executor.run_test("print('hello')", test_type="python")

        assert result.success is True
        call_args = mock_popen.call_args[0][0]
        assert call_args[0] == "python"

    def test_run_test_empty_code(
        self, executor: MCPExecutor, real_tmp_dir: Path
    ) -> None:
        """run_test con código vacío debe ejecutarse sin error."""
        with patch.object(tempfile, "mkdtemp", return_value=str(real_tmp_dir)):
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0

            with patch.object(subprocess, "Popen", return_value=mock_proc):  # noqa: SIM117
                with patch("shutil.rmtree"):
                    result = executor.run_test("", test_type="python")

        assert result is not None

    def test_run_test_cleanup_on_failure(
        self, executor: MCPExecutor, real_tmp_dir: Path
    ) -> None:
        """run_test debe limpiar temp files incluso si falla."""
        with patch.object(tempfile, "mkdtemp", return_value=str(real_tmp_dir)):  # noqa: SIM117
            with patch.object(subprocess, "Popen", side_effect=FileNotFoundError("no pytest")):
                with patch("shutil.rmtree") as mock_rmtree:
                    result = executor.run_test("def test_fail(): pass")

        assert result.success is False
        mock_rmtree.assert_called_once()

    def test_run_test_cleanup_error_swallowed(
        self, executor: MCPExecutor, real_tmp_dir: Path
    ) -> None:
        """run_test debe tragar errores de limpieza (best-effort)."""
        with patch.object(tempfile, "mkdtemp", return_value=str(real_tmp_dir)):
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("ok", "")
            mock_proc.returncode = 0

            with patch.object(subprocess, "Popen", return_value=mock_proc):  # noqa: SIM117
                with patch("shutil.rmtree") as mock_rmtree:
                    mock_rmtree.side_effect = PermissionError("cannot delete")
                    result = executor.run_test("pass")

        assert result.success is True

    def test_run_test_pytest_with_timeout(
        self, executor: MCPExecutor, real_tmp_dir: Path
    ) -> None:
        """run_test debe pasar timeout a execute_tool."""
        with patch.object(tempfile, "mkdtemp", return_value=str(real_tmp_dir)):
            mock_proc = MagicMock()
            mock_proc.communicate.return_value = ("", "")
            mock_proc.returncode = 0

            with patch.object(subprocess, "Popen", return_value=mock_proc) as mock_popen:  # noqa: SIM117
                with patch("shutil.rmtree"):
                    executor.run_test("pass", test_type="pytest", timeout=3)

        mock_popen.return_value.communicate.assert_called_once_with(timeout=3)

class TestExecutionLog:
    """Tests de get_execution_log y clear_log."""

    def test_get_log_empty(self, executor: MCPExecutor) -> None:
        """get_execution_log debe retornar lista vacía si no hay ejecuciones."""
        assert executor.get_execution_log() == []

    def test_get_log_with_entries(self, executor: MCPExecutor) -> None:
        """get_execution_log debe retornar entradas en orden reverso."""
        mock_proc = MagicMock()
        mock_proc.communicate.return_value = ("ok", "")
        mock_proc.returncode = 0

        with patch.object(subprocess, "Popen", return_value=mock_proc):
            executor.execute_tool("echo", {"n": 1})
            executor.execute_tool("echo", {"n": 2})

        log = executor.get_execution_log()
        assert len(log) == 2
        assert log[0]["params"]["n"] == 2  # newest first

    def test_get_log_limit(self, executor: MCPExecutor) -> None:
        """get_execution_log debe respetar el límite de entradas."""
        mock_proc = MagicMock()
        mock_proc.communicate.return_value = ("ok", "")
        mock_proc.returncode = 0

        with patch.object(subprocess, "Popen", return_value=mock_proc):
            for i in range(10):
                executor.execute_tool("echo", {"n": i})

        log = executor.get_execution_log(limit=3)
        assert len(log) == 3

    def test_clear_log(self, executor: MCPExecutor) -> None:
        """clear_log debe vaciar el log de ejecución."""
        mock_proc = MagicMock()
        mock_proc.communicate.return_value = ("ok", "")
        mock_proc.returncode = 0

        with patch.object(subprocess, "Popen", return_value=mock_proc):
            executor.execute_tool("echo", {})

        assert len(executor._execution_log) == 1
        executor.clear_log()
        assert executor._execution_log == []
        assert executor.get_execution_log() == []

class TestEdgeCases:
    """Tests de casos borde del MCPExecutor."""

    def test_sandbox_result_defaults(self) -> None:
        """SandboxResult debe tener valores por defecto adecuados."""
        r = SandboxResult(success=False, output="", error="", execution_time=0.0)
        assert r.trace_id == ""
        assert r.exit_code == -1

    def test_sandbox_result_to_dict_roundtrip(self) -> None:
        """SandboxResult.to_dict debe incluir todos los campos."""
        r = SandboxResult(
            success=True,
            output="out",
            error="err",
            execution_time=2.5,
            trace_id="t1",
            exit_code=0,
        )
        d = r.to_dict()
        r2 = SandboxResult(**d)
        assert r2.success == r.success
        assert r2.output == r.output
        assert r2.execution_time == r.execution_time

    def test_execute_tool_creates_trace_id(self, executor: MCPExecutor) -> None:
        """execute_tool debe generar un trace_id único."""
        mock_proc = MagicMock()
        mock_proc.communicate.return_value = ("ok", "")
        mock_proc.returncode = 0

        with patch.object(subprocess, "Popen", return_value=mock_proc):
            r1 = executor.execute_tool("echo", {})
            r2 = executor.execute_tool("echo", {})

        assert r1.trace_id != r2.trace_id
        assert len(r1.trace_id) == 12

    def test_log_execution_entry_structure(self, executor: MCPExecutor) -> None:
        """Cada entrada del log debe tener la estructura correcta."""
        mock_proc = MagicMock()
        mock_proc.communicate.return_value = ("output", "err")
        mock_proc.returncode = 1

        with patch.object(subprocess, "Popen", return_value=mock_proc):
            executor.execute_tool("echo", {"test": 1})

        entry = executor._execution_log[0]
        assert "timestamp" in entry
        assert "trace_id" in entry
        assert "tool_name" in entry
        assert "params" in entry
        assert "success" in entry
        assert "execution_time" in entry
        assert "exit_code" in entry
        assert entry["tool_name"] == "echo"
        assert entry["success"] is False

    def test_multiple_allowed_commands_filter(self) -> None:
        """Executor con lista permitida debe rechazar tools fuera de lista."""
        exe = MCPExecutor(allowed_commands=["pytest"])
        result = exe.execute_tool("shell", {"command": "rm -rf /"})
        assert result.success is False
        assert "not in the allowed list" in result.error

    def test_validate_output_unknown_type(self, executor: MCPExecutor) -> None:
        """validate_output con tipo desconocido debe ignorarlo."""
        valid, _msg = executor.validate_output("x", {"type": "unknown_type"})
        assert valid is True  # py_type is None, so check is skipped
