"""Helpers puros de resolucion de comandos y truncado para ``mcp_executor``.

WHAT: construye argv segun el nombre de tool y trunca salidas largas.
WHY: mantener ``mcp_executor.py`` por debajo de 500 lineas (regla AGR) sin
cambiar firmas publicas ni comportamiento.
WHERE: importado por ``harness/tools_sandbox/mcp_executor.py``.
"""
from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path
from typing import Any

logger = logging.getLogger("harness.tools_sandbox.mcp_executor")


def _pytest_command(params: dict[str, Any]) -> list[str]:
    """Construye argv de pytest con test_path y args.

    Args:
        params: Parametros de la tool.

    Returns:
        Comando argv para ejecutar pytest.
    """
    test_path = params.get("test_path", "tests")
    args = params.get("args", [])
    return ["pytest", test_path, *args]


def _python_command(params: dict[str, Any]) -> list[str]:
    """Construye argv de python con script y args.

    Args:
        params: Parametros de la tool.

    Returns:
        Comando argv para ejecutar python.
    """
    script = params.get("script", "")
    args = params.get("args", [])
    return ["python", script, *args]


def _shell_command(params: dict[str, Any], platform: str) -> list[str]:
    """Construye argv de shell segun plataforma.

    Args:
        params: Parametros de la tool.
        platform: Valor de ``sys.platform``.

    Returns:
        Comando argv para ejecutar el shell.

    Raises:
        ValueError: Si falta el parametro ``command``.
    """
    command = params.get("command", "")
    if not command:
        raise ValueError("'command' parameter is required for shell tool.")
    if platform == "win32":
        return ["cmd", "/c", command]
    return ["sh", "-c", command]


def _echo_command(params: dict[str, Any], platform: str) -> list[str]:
    """Construye argv de echo segun plataforma.

    Args:
        params: Parametros de la tool.
        platform: Valor de ``sys.platform``.

    Returns:
        Comando argv para imprimir los parametros.
    """
    text = json.dumps(params) if params else "no params"
    if platform == "win32":
        return ["cmd", "/c", "echo", text]
    return ["echo", text]


def _truncate_output(text: str, max_bytes: int) -> str:
    """Trunca la salida si supera el limite de bytes indicado.

    Args:
        text: Salida cruda del subproceso.
        max_bytes: Limite maximo de caracteres a conservar.

    Returns:
        Salida original o truncada con sufijo indicador.
    """
    if len(text) > max_bytes:
        return text[:max_bytes] + "\n... (truncated)"
    return text


def _write_test_file(tmp_dir: Path, code: str) -> Path:
    """Escribe el codigo de prueba en un archivo temporal.

    Args:
        tmp_dir: Directorio temporal ya creado.
        code: Codigo fuente a escribir.

    Returns:
        Ruta del archivo python temporal.
    """
    tmp_file = tmp_dir / "test_code.py"
    tmp_file.write_text(code, encoding="utf-8")
    return tmp_file


def _cleanup_tmp_dir(tmp_dir: Path) -> None:
    """Elimina best-effort el directorio temporal de la prueba.

    Args:
        tmp_dir: Directorio temporal a eliminar.
    """
    try:
        shutil.rmtree(str(tmp_dir), ignore_errors=True)
    except Exception as exc:  # noqa: BLE001
        logger.warning("mcp_executor: %s", exc)


def _log_subprocess_start(cmd: list[str], timeout: int, trace_id: str) -> None:
    """Registra en debug el comando y timeout a ejecutar.

    Args:
        cmd: Comando argv a ejecutar.
        timeout: Timeout en segundos.
        trace_id: Identificador del trace.
    """
    logger.debug(
        "Executing [trace_id=%s]: %s (timeout=%ds)",
        trace_id, " ".join(str(c) for c in cmd), timeout,
    )
