"""
MCP Manager — manages a pool of MCP client connections to multiple servers.

Provides a unified interface to discover and execute tools across
all registered MCP servers. Tools are resolved by name and routed
to the appropriate server automatically.

SP-18: fachada sobre ``mcp_manager_config``, ``mcp_manager_core`` y
``mcp_manager_resilience``; re-exporta la API historica y conserva el
comportamiento exacto (``MCPClient`` se resuelve aqui para seguir parcheable).
"""

from __future__ import annotations

import logging
import time  # noqa: F401
from dataclasses import (
    dataclass,  # noqa: F401
    field,  # noqa: F401
)
from typing import (
    Any,
    Literal,  # noqa: F401
)

from .mcp_client import MCPClient, MCPResult, MCPTool  # noqa: F401
from .mcp_manager_config import (  # noqa: F401
    _CONFIG_WHERE,
    _DEFAULT_CACHE_TTL,
    _VALID_TRANSPORTS,
    MCPConfigError,
    MCPServerConfig,
)
from .mcp_manager_core import _MCPManagerCoreMixin
from .mcp_manager_resilience import _MCPManagerResilienceMixin

logger = logging.getLogger(__name__)


class MCPManager(_MCPManagerCoreMixin, _MCPManagerResilienceMixin):
    """
    Manages connections to multiple MCP servers and provides unified
    tool discovery and execution.

    Usage::

        manager = MCPManager()
        manager.load_servers("path/to/mcp_servers.yaml")

        # Enable a server
        manager.enable_server("filesystem")
        manager.connect_all()

        # Execute any tool across all servers
        result = manager.execute("read_file", {"path": "/tmp/test.txt"})

        # Get a tool by name
        tool = manager.get_tool("read_file")
    """

    def __init__(
        self,
        circuit_threshold: int = 5,
        circuit_cooldown: float = 60.0,
        strict_security: bool = False,
    ) -> None:
        """Inicializa el manager con circuit breaker por servidor."""
        self._servers: dict[str, MCPServerConfig] = {}
        self._clients: dict[str, MCPClient] = {}
        self._tool_index: dict[str, MCPTool] = {}  # tool_name -> MCPTool
        # Indice invertido tool -> server (solo enabled). Se construye de forma
        # perezosa y se invalida al registrar/habilitar/deshabilitar/eliminar
        # servidores: find_server_for_tool pasa de O(total_tools) a O(1).
        self._tool_server_index: dict[str, str] | None = None
        self._index_ts: float = 0.0
        self._cache_ttl: float = _DEFAULT_CACHE_TTL
        self._circuit_threshold: int = max(1, int(circuit_threshold))
        self._circuit_cooldown: float = max(1.0, float(circuit_cooldown))
        self._circuit_state: dict[str, dict[str, Any]] = {}
        self._strict_security: bool = bool(strict_security)

    def _new_client(self) -> MCPClient:
        """Crea un cliente MCP resolviendo ``MCPClient`` en esta fachada.

        Returns:
            Instancia nueva de ``MCPClient`` (parcheable desde el modulo).
        """
        return MCPClient()

    @classmethod
    def wired(cls, config_path: Any = None, base_dir: Any = None) -> MCPManager:
        """Factory: manager cargado + bridge inter-proyecto cableado."""
        m = cls()
        if config_path is not None:
            try:
                m.load_servers(str(config_path))
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "mcp_manager: no se pudo cargar config %s: %s",
                    config_path,
                    exc,
                )
        try:
            from .mcp_project_bridge import register_project_bridge
            register_project_bridge(m, base_dir=base_dir)
        except Exception as exc:  # noqa: BLE001
            logger.debug(
                "mcp_manager: bridge inter-proyecto no cableado: %s", exc
            )
        return m
