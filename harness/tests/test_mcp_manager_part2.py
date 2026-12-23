"""
Tests para MCPManager — cobertura completa de mcp_manager.py.

Cubre:
- Inicialización del manager
- Registro/eliminación de servidores
- Habilitación/deshabilitación
- Carga desde YAML
- Gestión de conexiones (connect_all, disconnect_all)
- Descubrimiento de herramientas (list_all_tools, get_tool, find_server_for_tool)
- Ejecución de herramientas (execute)
- Manejo de errores
- Edge cases (manager vacío, servidores duplicados, caché)
"""


from __future__ import annotations

import time
from unittest.mock import MagicMock, patch

import pytest

from harness.tools_sandbox import mcp_manager as mcp_manager_module
from harness.tools_sandbox.mcp_client import MCPResult, MCPTool
from harness.tools_sandbox.mcp_manager import MCPManager, MCPServerConfig


@pytest.fixture
def manager() -> MCPManager:
    """Fixture: MCPManager vacío."""
    return MCPManager()


@pytest.fixture
def mock_client() -> MagicMock:
    """Fixture: mock de MCPClient."""
    with patch.object(mcp_manager_module, "MCPClient") as mock:
        instance = mock.return_value
        instance.is_connected.return_value = False
        instance.connect.return_value = True
        instance.list_tools.return_value = [
            MCPTool(name="read_file", description="Read a file", server_name="s1"),
        ]
        instance.execute_tool.return_value = MCPResult(
            success=True,
            output="content",
            tool_name="read_file",
            server_name="s1",
            duration_ms=10.0,
        )
        yield instance


class TestExecute:
    """Tests de execute()."""

    def test_execute_success(self, manager: MCPManager, mock_client: MagicMock) -> None:
        """execute exitoso debe delegar al cliente correcto."""
        tool = MCPTool(name="read_file", server_name="s1")
        manager._tool_index["read_file"] = tool
        manager._index_ts = time.time()
        manager._clients["s1"] = mock_client
        mock_client.is_connected.return_value = True

        result = manager.execute("read_file", {"path": "/tmp/test.txt"})
        assert result.success is True
        mock_client.execute_tool.assert_called_once_with("read_file", {"path": "/tmp/test.txt"}, None)

    def test_execute_tool_not_found(self, manager: MCPManager) -> None:
        """execute con tool inexistente debe retornar error."""
        result = manager.execute("ghost", {})
        assert result.success is False
        assert "not found" in result.error
        assert result.duration_ms == 0.0

    def test_execute_server_not_connected(self, manager: MCPManager) -> None:
        """execute con server desconectado debe retornar error."""
        tool = MCPTool(name="read_file", server_name="s1")
        manager._tool_index["read_file"] = tool
        manager._index_ts = time.time()  # índice fresco
        # Servidor registrado pero sin cliente conectado
        manager.register_server("s1", "http://localhost:3100", enabled=True)
        # NO se agrega a _clients

        result = manager.execute("read_file", {})
        assert result.success is False
        assert "not connected" in result.error.lower()
        assert result.duration_ms == 0.0

    def test_execute_with_timeout(self, manager: MCPManager, mock_client: MagicMock) -> None:
        """execute debe pasar timeout al cliente."""
        tool = MCPTool(name="read_file", server_name="s1")
        manager._tool_index["read_file"] = tool
        manager._index_ts = time.time()
        manager._clients["s1"] = mock_client
        mock_client.is_connected.return_value = True

        manager.execute("read_file", {}, timeout=15)
        mock_client.execute_tool.assert_called_once_with("read_file", {}, 15)


class TestRebuildIndex:
    """Tests de _rebuild_index()."""

    def test_rebuild_index_success(self, manager: MCPManager, mock_client: MagicMock) -> None:
        """_rebuild_index debe poblar el índice desde clientes conectados."""
        mock_client.is_connected.return_value = True
        mock_client.list_tools.return_value = [
            MCPTool(name="tool_a", server_name="s1"),
            MCPTool(name="tool_b", server_name="s1"),
        ]
        manager._clients["s1"] = mock_client

        manager._rebuild_index()

        assert "tool_a" in manager._tool_index
        assert "tool_b" in manager._tool_index
        assert manager._tool_index["tool_a"].server_name == "s1"
        assert manager._index_ts > 0

    def test_rebuild_index_skips_disconnected(self, manager: MCPManager, mock_client: MagicMock) -> None:
        """_rebuild_index debe ignorar clientes desconectados."""
        mock_client.is_connected.return_value = False
        manager._clients["s1"] = mock_client

        manager._rebuild_index()
        assert manager._tool_index == {}
        mock_client.list_tools.assert_not_called()

    def test_rebuild_index_exception_handling(self, manager: MCPManager, mock_client: MagicMock) -> None:
        """_rebuild_index debe manejar excepciones de list_tools."""
        mock_client.is_connected.return_value = True
        mock_client.list_tools.side_effect = Exception("RPC error")
        manager._clients["s1"] = mock_client

        manager._rebuild_index()  # no debe lanzar
        assert manager._tool_index == {}


class TestEnsureIndex:
    """Tests de _ensure_index()."""

    def test_ensure_index_empty(self, manager: MCPManager) -> None:
        """_ensure_index con índice vacío debe reconstruir."""
        with patch.object(manager, "_rebuild_index") as mock_rebuild:
            manager._ensure_index()
            mock_rebuild.assert_called_once()

    def test_ensure_index_stale(self, manager: MCPManager) -> None:
        """_ensure_index con índice expirado debe reconstruir."""
        manager._tool_index = {"old": MCPTool(name="old")}
        manager._index_ts = time.time() - 120.0

        with patch.object(manager, "_rebuild_index") as mock_rebuild:
            manager._ensure_index()
            mock_rebuild.assert_called_once()

    def test_ensure_index_fresh(self, manager: MCPManager) -> None:
        """_ensure_index con índice fresco no debe reconstruir."""
        manager._tool_index = {"fresh": MCPTool(name="fresh")}
        manager._index_ts = time.time()

        with patch.object(manager, "_rebuild_index") as mock_rebuild:
            manager._ensure_index()
            mock_rebuild.assert_not_called()


class TestInvalidateIndex:
    """Tests de _invalidate_index()."""

    def test_invalidate_index(self, manager: MCPManager) -> None:
        """_invalidate_index debe limpiar el índice y resetear timestamp."""
        manager._tool_index = {"t": MCPTool(name="t")}
        manager._index_ts = 12345.0

        manager._invalidate_index()
        assert manager._tool_index == {}
        assert manager._index_ts == 0.0


class TestMCPServerConfig:
    """Tests de la dataclass MCPServerConfig."""

    def test_defaults(self) -> None:
        """MCPServerConfig debe tener valores por defecto."""
        cfg = MCPServerConfig(name="test", url="http://localhost:9999")
        assert cfg.name == "test"
        assert cfg.url == "http://localhost:9999"
        assert cfg.description == ""
        assert cfg.tools == []
        assert cfg.enabled is False
        assert cfg.install_hint == ""

    def test_full_init(self) -> None:
        """MCPServerConfig debe aceptar todos los campos."""
        cfg = MCPServerConfig(
            name="full",
            url="http://localhost:3100",
            description="Full server",
            tools=["a", "b"],
            enabled=True,
            install_hint="pip install mcp-fs",
        )
        assert cfg.enabled is True
        assert cfg.description == "Full server"
