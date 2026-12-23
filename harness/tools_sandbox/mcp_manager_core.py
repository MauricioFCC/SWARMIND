"""Mixin de registro, conexiones y herramientas del ``MCPManager``.

WHAT: alta/baja de servidores, ``connect_all``, indice de tools y ``execute``.
WHY: separar la gestion base de la fachada sin ciclos de imports.
WHERE: heredado por ``MCPManager`` en ``mcp_manager``.
"""

from __future__ import annotations

import logging
import time
from typing import TYPE_CHECKING, Any, Literal

from .mcp_client import MCPClient, MCPResult, MCPTool
from .mcp_manager_config import MCPServerConfig

logger = logging.getLogger("harness.tools_sandbox.mcp_manager")


class _MCPManagerCoreMixin:
    """Registro de servidores, conexiones, indice de tools y ejecucion."""

    _servers: dict[str, MCPServerConfig]
    _clients: dict[str, MCPClient]
    _tool_index: dict[str, MCPTool]
    _tool_server_index: dict[str, str] | None
    _index_ts: float
    _cache_ttl: float
    _circuit_threshold: int
    _circuit_cooldown: float
    _circuit_state: dict[str, dict[str, Any]]
    _strict_security: bool

    if TYPE_CHECKING:
        def _new_client(self) -> MCPClient: ...

        def record_success(self, server_name: str) -> None: ...

        def record_failure(self, server_name: str) -> None: ...

        def is_circuit_open(self, server_name: str) -> bool: ...

        def security_scan_server(self, name: str) -> list[Any]: ...

    def register_server(
        self,
        name: str,
        url: str = "",
        tools: list[str] | None = None,
        enabled: bool = False,
        description: str = "",
        install_hint: str = "",
        transport: Literal["http", "stdio"] = "http",
        command: str = "",
        args: list[str] | None = None,
        env: dict[str, str] | None = None,
    ) -> None:
        """
        Register a new MCP server (transporte http o stdio).

        Args:
            name: Unique server name.
            url: Server URL (e.g. http://localhost:3100). Obligatoria para http.
            tools: List of tool names this server provides.
            enabled: Whether to auto-connect on startup.
            description: Human-readable description.
            install_hint: How to install this server.
            transport: ``"http"`` (red) o ``"stdio"`` (subproceso).
            command: Ejecutable a lanzar. Obligatorio para stdio.
            args: Argumentos del ejecutable ``command`` (stdio).
            env: Variables de entorno extra para el subproceso (stdio).

        Raises:
            MCPConfigError: si la configuración no es coherente (ver
                :class:`MCPServerConfig`).
        """
        self._servers[name] = MCPServerConfig(
            name=name,
            url=url,
            tools=tools or [],
            enabled=enabled,
            description=description,
            install_hint=install_hint,
            transport=transport,
            command=command,
            args=args or [],
            env=env or {},
        )
        self._tool_server_index = None
        target = f"command={command!r}" if transport == "stdio" else f"url={url}"
        logger.info(
            "Registered MCP server '%s' (%s: %s, enabled=%s)",
            name,
            transport,
            target,
            enabled,
        )

    def remove_server(self, name: str) -> None:
        """Remove a server and disconnect its client."""
        if name in self._clients:
            self._clients[name].disconnect()
            del self._clients[name]
        self._servers.pop(name, None)
        self._invalidate_index()

    def enable_server(self, name: str) -> None:
        """Enable a server (will connect on next ``connect_all``)."""
        if name in self._servers:
            self._servers[name].enabled = True
            self._tool_server_index = None
            logger.info("Enabled MCP server '%s'", name)

    def disable_server(self, name: str) -> None:
        """Disable and disconnect a server."""
        if name in self._clients:
            self._clients[name].disconnect()
            del self._clients[name]
        if name in self._servers:
            self._servers[name].enabled = False
        self._invalidate_index()

    def load_servers(self, config_path: str) -> int:
        """
        Load server definitions from a YAML file.

        Args:
            config_path: Path to mcp_servers.yaml.

        Returns:
            Number of servers loaded.
        """
        try:
            import yaml

            with open(config_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f) or {}

            servers_raw = data.get("servers", [])
            count = 0
            for s in servers_raw:
                self.register_server(
                    name=s.get("name", f"server-{count}"),
                    url=s.get("url", ""),
                    tools=s.get("tools", []),
                    enabled=s.get("enabled", False),
                    description=s.get("description", ""),
                    install_hint=s.get("install_hint", ""),
                    transport=s.get("transport", "http"),
                    command=s.get("command", ""),
                    args=s.get("args", []),
                    env=s.get("env", {}),
                )
                count += 1

            logger.info("Loaded %d MCP servers from %s", count, config_path)
            # Auto-connect enabled servers
            self.connect_all()
            return count

        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to load MCP servers: %s", exc)
            return 0

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def connect_all(self) -> int:
        """
        Connect to all enabled servers.

        Returns:
            Number of successful connections.
        """
        connected = 0
        for name, config in self._servers.items():
            if not config.enabled:
                continue
            if self.is_circuit_open(name):
                logger.info("Skipping '%s' (circuit open)", name)
                continue
            if self._strict_security:
                critical = [f for f in self.security_scan_server(name) if getattr(f, 'severity', '') == 'critical']
                if critical:
                    logger.warning("Skipping '%s' (security findings: %d)", name, len(critical))
                    self.record_failure(name)
                    continue
            if name in self._clients and self._clients[name].is_connected():
                connected += 1
                continue

            client = self._new_client()
            if config.is_stdio():
                connected_ok = client.connect_stdio(
                    config.command, config.args, config.env
                )
                where = f"stdio:{config.command}"
            else:
                connected_ok = client.connect(config.url)
                where = config.url

            if connected_ok:
                self._clients[name] = client
                connected += 1
                self.record_success(name)
                logger.info("Connected to MCP server '%s' at %s", name, where)
            else:
                self.record_failure(name)
                logger.warning("Failed to connect to MCP server '%s'", name)

        if connected:
            self._invalidate_index()
        return connected

    def disconnect_all(self) -> None:
        """Disconnect from all servers."""
        for client in self._clients.values():
            client.disconnect()
        self._clients.clear()
        self._invalidate_index()
        logger.info("Disconnected from all MCP servers.")

    def get_connected_servers(self) -> list[str]:
        """Return names of currently connected servers."""
        return [
            name
            for name, client in self._clients.items()
            if client.is_connected()
        ]

    # ------------------------------------------------------------------
    # Tool discovery
    # ------------------------------------------------------------------

    def list_all_tools(self) -> list[MCPTool]:
        """
        List all tools available across all connected servers.

        Results are cached for ``cache_ttl`` seconds.
        """
        if self._tool_index and (time.time() - self._index_ts) < self._cache_ttl:
            return list(self._tool_index.values())

        self._rebuild_index()
        return list(self._tool_index.values())

    def get_tool(self, name: str) -> MCPTool | None:
        """
        Find a tool by name across all connected servers.

        Args:
            name: Tool name to look up.

        Returns:
            ``MCPTool`` if found, ``None`` otherwise.
        """
        self._ensure_index()
        return self._tool_index.get(name)

    def find_server_for_tool(self, tool_name: str) -> str | None:
        """Find which server provides a given tool.

        Complejidad O(1) amortizada: usa el indice invertido
        ``tool -> server`` (solo servidores habilitados), reconstruido solo
        cuando cambia el registro de servidores.
        """
        if self._tool_server_index is None:
            index: dict[str, str] = {}
            for name, config in self._servers.items():
                if not config.enabled:
                    continue
                for tool in config.tools:
                    index.setdefault(tool, name)
            self._tool_server_index = index
        return self._tool_server_index.get(tool_name)

    def execute(
        self,
        tool_name: str,
        params: dict[str, Any],
        timeout: int | None = None,
    ) -> MCPResult:
        """
        Execute a tool on the appropriate MCP server.

        The tool is resolved by name to the server that provides it.

        Args:
            tool_name: Name of the tool to execute.
            params: Parameters for the tool.
            timeout: Optional per-call timeout.

        Returns:
            ``MCPResult`` with execution details.
        """
        self._ensure_index()

        tool = self._tool_index.get(tool_name)
        if not tool:
            return MCPResult(
                success=False,
                output=None,
                tool_name=tool_name,
                server_name="",
                duration_ms=0.0,
                error=f"Tool '{tool_name}' not found in any connected server",
            )

        server_name = tool.server_name
        if self.is_circuit_open(server_name):
            return MCPResult(
                success=False,
                output=None,
                tool_name=tool_name,
                server_name=server_name,
                duration_ms=0.0,
                error=f"Circuit open for server '{server_name}'",
            )
        client = self._clients.get(server_name)
        if not client or not client.is_connected():
            self.record_failure(server_name)
            return MCPResult(
                success=False,
                output=None,
                tool_name=tool_name,
                server_name=server_name,
                duration_ms=0.0,
                error=f"Server '{server_name}' is not connected",
            )

        result = client.execute_tool(tool_name, params, timeout)
        if getattr(result, "success", False):
            self.record_success(server_name)
        else:
            self.record_failure(server_name)
        return result

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _ensure_index(self) -> None:
        """Rebuild tool index if stale or empty."""
        if not self._tool_index or (time.time() - self._index_ts) > self._cache_ttl:
            self._rebuild_index()

    def _rebuild_index(self) -> None:
        """Rebuild the tool index from all connected clients."""
        self._tool_index.clear()
        for server_name, client in self._clients.items():
            if not client.is_connected():
                continue
            try:
                tools = client.list_tools()
                for tool in tools:
                    tool.server_name = server_name
                    self._tool_index[tool.name] = tool
            except Exception as exc:  # noqa: BLE001
                logger.warning(
                    "Failed to list tools from '%s': %s", server_name, exc
                )

        self._index_ts = time.time()
        logger.debug(
            "Rebuilt tool index: %d tools from %d servers",
            len(self._tool_index),
            len(self._clients),
        )

    def _invalidate_index(self) -> None:
        """Force the tool index to be rebuilt on next access."""
        self._tool_index.clear()
        self._tool_server_index = None
        self._index_ts = 0.0

    def set_cache_ttl(self, ttl_seconds: float) -> None:
        """Set the tool index cache TTL."""
        self._cache_ttl = max(1.0, ttl_seconds)
