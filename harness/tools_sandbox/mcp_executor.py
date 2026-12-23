"""
Secure execution environment for MCP (Model Context Protocol) tools.

Provides a sandboxed executor that runs tools via subprocess with timeouts,
validates outputs against schemas, and logs every execution with a trace_id.
"""
from __future__ import annotations

import logging
import subprocess
import tempfile
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from harness.security.sandbox_guard import check_command

from .mcp_executor_support import (
    _cleanup_tmp_dir,
    _echo_command,
    _log_subprocess_start,
    _pytest_command,
    _python_command,
    _shell_command,
    _truncate_output,
    _write_test_file,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_DEFAULT_TIMEOUT = 30  # seconds
_MAX_OUTPUT_BYTES = 1_048_576  # 1 MB

# Allowlist segura por defecto: NO incluye "shell" (arbitrary command exec,
# CWE-78). Pasar ``allowed_commands=None`` de forma explicita significa
# DENY-ALL (ninguna tool permitida) en vez de allow-all.
DEFAULT_ALLOWED_COMMANDS: tuple[str, ...] = ("pytest", "python", "echo")
_SHELL_TOOL = "shell"


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------


@dataclass
class SandboxResult:
    """Result of a sandboxed tool execution."""

    success: bool
    output: str
    error: str
    execution_time: float  # seconds
    trace_id: str = ""
    exit_code: int = -1

    def to_dict(self) -> dict[str, Any]:
        """To dict."""
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "execution_time": self.execution_time,
            "trace_id": self.trace_id,
            "exit_code": self.exit_code,
        }


# ---------------------------------------------------------------------------
# MCPExecutor
# ---------------------------------------------------------------------------


class MCPExecutor:
    """
    Sandboxed executor for MCP tools.

    Tools are run as isolated subprocesses with configurable timeouts,
    output limits, and optional schema validation.

    Typical usage::

        executor = MCPExecutor()
        result = executor.execute_tool(
            "pytest",
            {"test_path": "tests/test_foo.py", "args": ["-v"]},
        )
        if result.success:
            logger.info(result.output)
    """

    def __init__(
        self,
        default_timeout: int = _DEFAULT_TIMEOUT,
        allowed_commands: list[str] | tuple[str, ...] | None = DEFAULT_ALLOWED_COMMANDS,
        workdir: str | None = None,
    ) -> None:
        """
        Args:
            default_timeout: Default timeout in seconds (default 30).
            allowed_commands: Allowlist de tools permitidas. Por defecto
                ``DEFAULT_ALLOWED_COMMANDS`` (``pytest``/``python``/``echo``),
                que NO incluye ``shell`` (deny-by-default, CWE-78). Pasar
                ``None`` explicito significa DENY-ALL (ninguna tool permitida).
            workdir: Working directory for subprocess execution.  If ``None``,
                the current working directory is used.
        """
        self.default_timeout = default_timeout
        # DENY por defecto: None => allowlist vacia (no allow-all).
        self.allowed_commands: list[str] = (
            [] if allowed_commands is None else list(allowed_commands)
        )
        self.workdir = workdir
        self._execution_log: list[dict[str, Any]] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def execute_tool(
        self, tool_name: str, params: dict[str, Any],
        timeout: int | None = None,
    ) -> SandboxResult:
        """Execute a tool in a sandboxed subprocess.

        The tool is resolved to a system command and invoked via
        ``subprocess.Popen`` with a timeout. Built-in mappings: ``"pytest"`` →
        ``pytest <test_path> [args]``; ``"python"`` → ``python <script> [args]``;
        ``"shell"`` → ``<command>`` (DESHABILITADA por defecto; requiere incluirla
        explicitamente en ``allowed_commands``); ``"echo"`` → echo the params
        (safe testing).

        Args:
            tool_name: Name / identifier of the tool.
            params: Parameters dict passed to the tool.
            timeout: Optional per-call timeout (overrides default).

        Returns:
            ``SandboxResult`` with execution details.
        """
        trace_id = uuid.uuid4().hex[:12]
        start = time.perf_counter()
        return self._execute_tool_impl(tool_name, params, timeout, trace_id, start)

    def _execute_tool_impl(
        self, tool_name: str, params: dict[str, Any], timeout: int | None,
        trace_id: str, start: float) -> SandboxResult:
        """Resuelve, valida y ejecuta una tool registrando el trace_id.

        Args:
            tool_name / params: tool solicitada y sus parametros.
            timeout: Timeout opcional de la ejecucion.
            trace_id / start: identificador y marca de tiempo inicial.

        Returns:
            SandboxResult de la ejecucion o del rechazo de seguridad.
        """
        try:
            cmd = self._resolve_command(tool_name, params)
        except ValueError as exc:
            return self._fail_execution(tool_name, params, start, trace_id, str(exc))
        normalized = tool_name.strip().lower()
        if normalized not in self.allowed_commands:
            msg = f"Command '{tool_name}' is not in the allowed list."
            return self._fail_execution(tool_name, params, start, trace_id, msg)
        if normalized == _SHELL_TOOL:
            decision = check_command(str(params.get("command", "")))
            if not decision.allowed:
                return self._fail_execution(
                    tool_name, params, start, trace_id, decision.reason
                )
        result = self._run_subprocess(cmd, timeout or self.default_timeout, trace_id)
        self._log_execution(tool_name, params, result)
        return result

    def _fail_execution(
        self, tool_name: str, params: dict[str, Any],
        start: float, trace_id: str, error: str,
    ) -> SandboxResult:
        """Construye, registra y retorna un SandboxResult fallido.

        Args:
            tool_name: Nombre de la tool solicitada.
            params: Parametros de la tool.
            start: Marca de tiempo inicial de la ejecucion.
            trace_id: Identificador del trace.
            error: Mensaje de error a reportar.

        Returns:
            SandboxResult con success=False y exit_code=-1.
        """
        elapsed = time.perf_counter() - start
        result = SandboxResult(
            success=False, output="", error=error,
            execution_time=round(elapsed, 4), trace_id=trace_id, exit_code=-1,
        )
        self._log_execution(tool_name, params, result)
        return result

    def validate_output(
        self, output: Any, schema: dict[str, Any],
    ) -> tuple[bool, str]:
        """
        Validate that an output value conforms to a JSON-like schema.

        The schema is a dict with optional keys:

        - ``"type"``: expected Python type name (e.g. ``"dict"``, ``"list"``, ``"str"``)
        - ``"required"``: list of required keys (for dict type)
        - ``"properties"``: dict of key -> sub-schema (for nested validation)

        Args:
            output: The value to validate.
            schema: Schema definition dict.

        Returns:
            ``(is_valid, message)`` tuple.
        """
        type_error = self._validate_type(output, schema)
        if type_error is not None:
            return False, type_error
        if isinstance(output, dict):
            return self._validate_dict(output, schema)
        return True, "Validation passed."

    def _validate_type(self, output: Any, schema: dict[str, Any]) -> str | None:
        """Valida el tipo esperado del valor contra el schema JSON-like.

        Args:
            output: Valor a validar.
            schema: Schema con clave opcional ``type``.

        Returns:
            Mensaje de error o None si el tipo coincide.
        """
        expected_type = schema.get("type")
        if not expected_type:
            return None
        type_map = {
            "string": str, "integer": int, "number": (int, float),
            "boolean": bool, "list": list, "dict": dict,
            "array": list, "object": dict, "null": type(None), "any": object,
        }
        py_type = type_map.get(expected_type)
        if py_type is not None and not isinstance(output, py_type):
            return (
                f"Expected type '{expected_type}', "
                f"got '{type(output).__name__}'"
            )
        return None

    def _validate_dict(
        self, output: dict[str, Any], schema: dict[str, Any],
    ) -> tuple[bool, str]:
        """Valida claves requeridas y propiedades anidadas de un dict.

        Args:
            output: Dict a validar.
            schema: Schema con ``required`` y ``properties`` opcionales.

        Returns:
            Tupla ``(is_valid, message)`` del resultado.
        """
        required = schema.get("required", [])
        missing = [k for k in required if k not in output]
        if missing:
            return False, f"Missing required keys: {missing}"
        for key, sub_schema in schema.get("properties", {}).items():
            if key in output:
                valid, msg = self.validate_output(output[key], sub_schema)
                if not valid:
                    return False, f"Key '{key}': {msg}"
        return True, "Validation passed."

    def run_test(
        self, code: str, test_type: str = "pytest",
        timeout: int | None = None,
    ) -> SandboxResult:
        """
        Run a test snippet in the sandbox.

        This is a convenience wrapper around ``execute_tool`` that writes
        the code to a temporary file and runs the selected test runner.

        Args:
            code: The test code as a string.
            test_type: Test runner type (``"pytest"``, ``"python"``).
            timeout: Optional per-call timeout.

        Returns:
            ``SandboxResult`` with execution details.
        """
        tmp_dir = Path(tempfile.mkdtemp(prefix="mcp_sandbox_"))
        try:
            tmp_file = _write_test_file(tmp_dir, code)
            return self._execute_test_file(tmp_file, test_type, timeout)
        finally:
            _cleanup_tmp_dir(tmp_dir)

    def _execute_test_file(
        self, tmp_file: Path, test_type: str, timeout: int | None
    ) -> SandboxResult:
        """Ejecuta el archivo temporal con el runner indicado.

        Args:
            tmp_file: Ruta del script temporal.
            test_type: Runner (``pytest`` o python plano).
            timeout: Timeout opcional de la ejecucion.

        Returns:
            SandboxResult de la ejecucion.
        """
        if test_type == "pytest":
            return self.execute_tool("pytest", {
                "test_path": str(tmp_file),
                "args": ["-x", "--tb=short"],
            }, timeout=timeout)
        return self.execute_tool("python", {
            "script": str(tmp_file),
            "args": [],
        }, timeout=timeout)

    def get_execution_log(
        self,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """
        Return recent execution log entries.

        Args:
            limit: Maximum number of entries to return (newest first).

        Returns:
            List of log entry dicts.
        """
        return list(reversed(self._execution_log[-limit:]))

    def clear_log(self) -> None:
        """Clear the execution log."""
        self._execution_log.clear()
        logger.info("MCPExecutor execution log cleared.")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _resolve_command(
        self, tool_name: str, params: dict[str, Any]
    ) -> list[str]:
        """
        Convert a tool name + params into a subprocess command list.

        Raises ``ValueError`` if the tool cannot be resolved.
        """
        import sys

        tool_name = tool_name.strip().lower()
        if tool_name == "pytest":
            return _pytest_command(params)
        if tool_name == "python":
            return _python_command(params)
        if tool_name == "shell":
            return _shell_command(params, sys.platform)
        if tool_name == "echo":
            return _echo_command(params, sys.platform)
        raise ValueError(f"Unknown tool: '{tool_name}'")

    def _run_subprocess(
        self, cmd: list[str], timeout: int, trace_id: str,
    ) -> SandboxResult:
        """Execute a command and return the SandboxResult."""
        start = time.perf_counter()
        _log_subprocess_start(cmd, timeout, trace_id)
        try:
            stdout, stderr, exit_code = self._spawn_and_communicate(cmd, timeout)
        except subprocess.TimeoutExpired:
            return self._timeout_result(timeout, start, trace_id)
        except FileNotFoundError as exc:
            elapsed = time.perf_counter() - start
            return self._failure_result(f"Command not found: {exc}", elapsed, trace_id)
        except Exception as exc:
            elapsed = time.perf_counter() - start
            logger.exception("Unexpected subprocess error [trace_id=%s]", trace_id)
            return self._failure_result(f"Unexpected error: {exc}", elapsed, trace_id)
        output = _truncate_output(stdout, _MAX_OUTPUT_BYTES)
        error = _truncate_output(stderr, _MAX_OUTPUT_BYTES)
        return SandboxResult(
            success=exit_code == 0, output=output.strip(), error=error.strip(),
            execution_time=round(time.perf_counter() - start, 4),
            trace_id=trace_id, exit_code=exit_code,
        )

    def _spawn_and_communicate(
        self, cmd: list[str], timeout: int
    ) -> tuple[str, str, int]:
        """Lanza el subproceso y espera su salida hasta el timeout.

        Args:
            cmd: Comando argv a ejecutar.
            timeout: Timeout en segundos.

        Returns:
            Tupla (stdout, stderr, exit_code).
        """
        proc = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            cwd=self.workdir, text=True,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
        return stdout, stderr, proc.returncode or 0

    def _timeout_result(
        self, timeout: int, start: float, trace_id: str
    ) -> SandboxResult:
        """Construye el SandboxResult de timeout de ejecucion.

        Args:
            timeout: Timeout configurado en segundos.
            start: Marca de tiempo inicial.
            trace_id: Identificador del trace.

        Returns:
            SandboxResult con error de timeout.
        """
        return SandboxResult(
            success=False, output="",
            error=f"Execution timed out after {timeout}s.",
            execution_time=round(time.perf_counter() - start, 4),
            trace_id=trace_id, exit_code=-1,
        )

    def _failure_result(
        self, error: str, elapsed: float, trace_id: str
    ) -> SandboxResult:
        """Construye el SandboxResult de fallo con error dado.

        Args:
            error: Mensaje de error a reportar.
            elapsed: Tiempo transcurrido en segundos.
            trace_id: Identificador del trace.

        Returns:
            SandboxResult con success=False y exit_code=-1.
        """
        return SandboxResult(
            success=False, output="", error=error,
            execution_time=round(elapsed, 4),
            trace_id=trace_id, exit_code=-1,
        )

    def _log_execution(
        self, tool_name: str, params: dict[str, Any], result: SandboxResult,
    ) -> None:
        """Record an execution entry in the internal log."""
        entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "trace_id": result.trace_id,
            "tool_name": tool_name,
            "params": params,
            "success": result.success,
            "execution_time": result.execution_time,
            "exit_code": result.exit_code,
        }
        self._execution_log.append(entry)

        if result.success:
            logger.info(
                "Tool '%s' OK [trace_id=%s, time=%.2fs]",
                tool_name,
                result.trace_id,
                result.execution_time,
            )
        else:
            logger.warning(
                "Tool '%s' FAILED [trace_id=%s, time=%.2fs, error=%s]",
                tool_name,
                result.trace_id,
                result.execution_time,
                result.error[:200],
            )
