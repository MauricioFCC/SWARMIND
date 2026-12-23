"""Mixin de circuit breaker, salud, reintentos y seguridad del ``MCPManager``.

WHAT: estado del circuito, ``health_check``, ``reconnect``, retry y scans.
WHY: separar la resiliencia de la fachada sin ciclos de imports.
WHERE: heredado por ``MCPManager`` en ``mcp_manager``.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from .mcp_client import MCPClient, MCPResult
from .mcp_manager_config import MCPServerConfig

logger = logging.getLogger("harness.tools_sandbox.mcp_manager")


class _MCPManagerResilienceMixin:
    """Circuit breaker, salud, reintentos, seguridad y contexto inter-proyecto."""

    _servers: dict[str, MCPServerConfig]
    _clients: dict[str, MCPClient]
    _circuit_state: dict[str, dict[str, Any]]
    _circuit_cooldown: float
    _circuit_threshold: int

    if TYPE_CHECKING:
        def _new_client(self) -> MCPClient: ...

        def _invalidate_index(self) -> None: ...

        def execute(
            self,
            tool_name: str,
            params: dict[str, Any],
            timeout: int | None = None,
        ) -> MCPResult: ...

    def _circuit(self, server_name: str) -> dict[str, Any]:
        state = self._circuit_state.get(server_name)
        if state is None:
            state = {'failures': 0, 'opened_at': None, 'state': 'closed'}
            self._circuit_state[server_name] = state
        return state

    def is_circuit_open(self, server_name: str) -> bool:
        import time as _t
        st = self._circuit(server_name)
        if st['state'] != 'open':
            return False
        opened_at = st.get('opened_at') or 0.0
        if (_t.monotonic() - opened_at) >= self._circuit_cooldown:
            st['state'] = 'half_open'
            return False
        return True

    def record_success(self, server_name: str) -> None:
        st = self._circuit(server_name)
        st['failures'] = 0
        st['opened_at'] = None
        st['state'] = 'closed'

    def record_failure(self, server_name: str) -> None:
        st = self._circuit(server_name)
        st['failures'] = int(st.get('failures', 0)) + 1
        if st['failures'] >= self._circuit_threshold and st['state'] != 'open':
            import time as _t
            st['state'] = 'open'
            st['opened_at'] = _t.monotonic()

    def reset_circuit(self, server_name: str) -> None:
        self._circuit_state.pop(server_name, None)

    def circuit_state(self, server_name: str) -> str:
        return str(self._circuit(server_name).get('state', 'closed'))

    # ------------------------------------------------------------------
    # Reliability helpers
    # ------------------------------------------------------------------

    def health_check(self, server_name: str) -> bool:
        cfg = self._servers.get(server_name)
        if cfg is None:
            return False
        client = self._clients.get(server_name)
        if client is None or not client.is_connected():
            if cfg.is_stdio():
                new_client = self._new_client()
                ok = new_client.connect_stdio(cfg.command, cfg.args, cfg.env)
            else:
                new_client = self._new_client()
                ok = new_client.connect(cfg.url)
            if not ok:
                self.record_failure(server_name)
                return False
            self._clients[server_name] = new_client
            client = new_client
        try:
            client.list_tools()
        except Exception:  # noqa: BLE001
            self.record_failure(server_name)
            return False
        self.record_success(server_name)
        return True

    def reconnect(self, server_name: str) -> bool:
        cfg = self._servers.get(server_name)
        if cfg is None:
            return False
        if server_name in self._clients:
            try:
                self._clients[server_name].disconnect()
            except Exception as exc:  # noqa: BLE001
                logger.debug(
                    "mcp_manager: disconnect de '%s' fallo: %s", server_name, exc
                )
            del self._clients[server_name]
        self._invalidate_index()
        if cfg.is_stdio():
            client = self._new_client()
            ok = client.connect_stdio(cfg.command, cfg.args, cfg.env)
        else:
            client = self._new_client()
            ok = client.connect(cfg.url)
        if ok:
            self._clients[server_name] = client
            self.record_success(server_name)
        else:
            self.record_failure(server_name)
        return ok

    def execute_with_retry(
        self,
        tool_name: str,
        params: dict[str, Any],
        retries: int = 2,
        backoff: float = 0.5,
        timeout: int | None = None,
    ) -> MCPResult:
        import time as _t
        last: MCPResult | None = None
        attempts = max(1, int(retries) + 1)
        for attempt in range(attempts):
            result = self.execute(tool_name, params, timeout=timeout)
            last = result
            if result.success:
                return result
            if attempt < attempts - 1:
                delay = max(0.0, float(backoff)) * (attempt + 1)
                _t.sleep(delay)
        assert last is not None
        return last

    # ------------------------------------------------------------------
    # Security (OWASP MCP Top-10)
    # ------------------------------------------------------------------

    def _server_entry_for_scan(self, cfg: MCPServerConfig) -> dict[str, Any]:
        entry: dict[str, Any] = {}
        if cfg.is_stdio():
            entry['command'] = [cfg.command, *cfg.args]
        else:
            entry['url'] = cfg.url
        if cfg.env:
            entry['env'] = dict(cfg.env)
        return entry

    def security_scan_server(self, name: str) -> list[Any]:
        try:
            from harness.security.mcp_security_scan import _scan_server
        except Exception:  # noqa: BLE001
            return []
        cfg = self._servers.get(name)
        if cfg is None:
            return []
        try:
            return list(_scan_server(name, self._server_entry_for_scan(cfg)))
        except Exception:  # noqa: BLE001
            return []

    def security_scan(self) -> list[Any]:
        findings: list[Any] = []
        for name in list(self._servers.keys()):
            findings.extend(self.security_scan_server(name))
        return findings

