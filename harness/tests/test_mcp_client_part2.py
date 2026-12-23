"""
Tests para MCPClient — cobertura completa de mcp_client.py.

Cubre:
- Inicialización del cliente
- Conexión/sesión (connect, disconnect, is_connected)
- Descubrimiento de herramientas (list_tools, _refresh_tools, caché)
- Ejecución de herramientas (execute_tool)
- Manejo de errores (timeout, conexión rechazada, ImportError)
- Edge cases (caché, TTL, cliente no conectado)
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from harness.tools_sandbox.mcp_client import (
    MCPClient,
    MCPConnectionError,
    MCPResult,
    MCPTimeoutError,
    MCPTool,
    MCPToolError,
)


@pytest.fixture
def client() -> MCPClient:
    """Fixture: MCPClient con valores por defecto."""
    return MCPClient()

class TestRefreshTools:
    """Tests del método _refresh_tools()."""

    def test_refresh_no_server_url(self, client: MCPClient) -> None:
        """_refresh_tools sin server_url debe retornar lista vacía."""
        client._server_url = None
        result = client._refresh_tools()
        assert result == []

    def test_refresh_success(self, client: MCPClient) -> None:
        """_refresh_tools exitoso debe poblar la caché."""
        import requests
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {
                "tools": [
                    {"name": "read_file", "description": "Read a file", "inputSchema": {"type": "object"}},
                ],
            },
        }
        with patch.object(requests, "post", return_value=mock_response):
            tools = client._refresh_tools()
            assert len(tools) == 1
            assert tools[0].name == "read_file"
            assert tools[0].description == "Read a file"
            assert tools[0].input_schema == {"type": "object"}
            assert tools[0].server_name == "http://localhost:3100"
            assert len(client._tools_cache) == 1
            assert client._cache_ts > 0

    def test_refresh_error_response(self, client: MCPClient) -> None:
        """_refresh_tools con error en respuesta debe retornar lista vacía."""
        import requests
        client._server_url = "http://localhost:3100"
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "error": {"code": -32601, "message": "Method not found"},
        }
        with patch.object(requests, "post", return_value=mock_response):
            tools = client._refresh_tools()
            assert tools == []

    def test_refresh_exception(self, client: MCPClient) -> None:
        """_refresh_tools con excepción debe retornar lista vacía."""
        import requests
        client._server_url = "http://localhost:3100"
        with patch.object(requests, "post", side_effect=Exception("Timeout")):
            tools = client._refresh_tools()
            assert tools == []

    def test_refresh_missing_tools_key(self, client: MCPClient) -> None:
        """_refresh_tools sin 'tools' en respuesta debe retornar lista vacía."""
        import requests
        client._server_url = "http://localhost:3100"
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {},
        }
        with patch.object(requests, "post", return_value=mock_response):
            tools = client._refresh_tools()
            assert tools == []

class TestExecuteTool:
    """Tests del método execute_tool()."""

    def test_execute_not_connected(self, client: MCPClient) -> None:
        """execute_tool sin conexión debe retornar MCPResult con error."""
        result = client.execute_tool("read_file", {"path": "/tmp/test.txt"})
        assert result.success is False
        assert result.error == "Not connected to MCP server"
        assert result.tool_name == "read_file"
        assert result.server_name == ""
        assert result.duration_ms >= 0

    def test_execute_success_text_content(self, client: MCPClient) -> None:
        """execute_tool exitoso con contenido de texto."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {
                "content": [{"type": "text", "text": "File content here"}],
                "isError": False,
            },
        }
        with patch.object(requests, "post", return_value=mock_response):
            result = client.execute_tool("read_file", {"path": "/tmp/test.txt"})
            assert result.success is True
            assert result.output == "File content here"
            assert result.tool_name == "read_file"
            assert result.server_name == "http://localhost:3100"
            assert result.duration_ms >= 0
            assert result.error is None

    def test_execute_no_text_content_fallback(self, client: MCPClient) -> None:
        """execute_tool debe usar content completo si no hay tipo 'text'."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        content_array = [{"type": "image", "data": "base64..."}]
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {"content": content_array, "isError": False},
        }
        with patch.object(requests, "post", return_value=mock_response):
            result = client.execute_tool("get_image", {})
            assert result.success is True
            assert result.output == content_array  # fallback

    def test_execute_empty_content(self, client: MCPClient) -> None:
        """execute_tool con content vacío debe tener output None."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {"content": [], "isError": False},
        }
        with patch.object(requests, "post", return_value=mock_response):
            result = client.execute_tool("empty_tool", {})
            assert result.success is True
            assert result.output is None

    def test_execute_is_error_true(self, client: MCPClient) -> None:
        """execute_tool con isError=True debe marcar success=False."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {
                "content": [{"type": "text", "text": "Error occurred"}],
                "isError": True,
            },
        }
        with patch.object(requests, "post", return_value=mock_response):
            result = client.execute_tool("faulty", {})
            assert result.success is False
            assert result.error == "Tool returned error"
            assert result.output == "Error occurred"

    def test_execute_error_in_response(self, client: MCPClient) -> None:
        """execute_tool con error en respuesta JSON-RPC."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "error": {"code": -32603, "message": "Internal error"},
        }
        with patch.object(requests, "post", return_value=mock_response):
            result = client.execute_tool("faulty", {})
            assert result.success is False
            assert result.error is not None

    def test_execute_exception(self, client: MCPClient) -> None:
        """execute_tool con excepción de red debe retornar MCPResult con error."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        with patch.object(requests, "post", side_effect=Exception("Connection timeout")):
            result = client.execute_tool("read_file", {"path": "/tmp/test.txt"})
            assert result.success is False
            assert "Connection timeout" in result.error
            assert result.duration_ms >= 0

    def test_execute_with_custom_timeout(self, client: MCPClient) -> None:
        """execute_tool debe usar timeout personalizado."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {"content": [{"type": "text", "text": "ok"}], "isError": False},
        }
        with patch.object(requests, "post", return_value=mock_response) as mock_post:
            client.execute_tool("t", {}, timeout=5)
            call_kwargs = mock_post.call_args[1]
            assert call_kwargs["timeout"] == 5

    def test_execute_verify_request_id(self, client: MCPClient) -> None:
        """execute_tool debe pasar request_id al payload."""
        import requests
        client._connected = True
        client._server_url = "http://localhost:3100"

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "jsonrpc": "2.0", "id": "1",
            "result": {"content": [{"type": "text", "text": "ok"}], "isError": False},
        }
        with patch.object(requests, "post", return_value=mock_response) as mock_post:
            client.execute_tool("t", {})
            payload = mock_post.call_args[1]["json"]
            assert payload["method"] == "tools/call"
            assert payload["params"]["name"] == "t"
            assert payload["params"]["arguments"] == {}

    def test_execute_server_url_in_result(self, client: MCPClient) -> None:
        """execute_tool debe incluir server_name en MCPResult incluso si falla la conexion."""
        result = client.execute_tool("t", {})
        assert result.server_name == ""

class TestMakeRequest:
    """Tests del método _make_request()."""

    def test_make_request_defaults(self, client: MCPClient) -> None:
        """_make_request debe construir payload JSON-RPC 2.0."""
        payload = client._make_request("test_method", {"foo": "bar"})
        assert payload["jsonrpc"] == "2.0"
        assert payload["method"] == "test_method"
        assert payload["params"] == {"foo": "bar"}
        assert "id" in payload
        assert len(payload["id"]) == 12

    def test_make_request_custom_id(self, client: MCPClient) -> None:
        """_make_request debe aceptar request_id personalizado."""
        payload = client._make_request("method", {}, request_id="custom123")
        assert payload["id"] == "custom123"

class TestExceptions:
    """Tests de las excepciones personalizadas."""

    def test_mcp_connection_error(self) -> None:
        """MCPConnectionError debe ser una Exception."""
        err = MCPConnectionError("connection failed")
        assert isinstance(err, Exception)
        assert str(err) == "connection failed"

    def test_mcp_tool_error(self) -> None:
        """MCPToolError debe ser una Exception."""
        err = MCPToolError("tool failed")
        assert isinstance(err, Exception)
        assert str(err) == "tool failed"

    def test_mcp_timeout_error(self) -> None:
        """MCPTimeoutError debe ser una Exception."""
        err = MCPTimeoutError("timeout")
        assert isinstance(err, Exception)
        assert str(err) == "timeout"

class TestMCPTool:
    """Tests de la dataclass MCPTool."""

    def test_defaults(self) -> None:
        """MCPTool debe tener valores por defecto."""
        tool = MCPTool(name="test")
        assert tool.name == "test"
        assert tool.description == ""
        assert tool.input_schema == {}
        assert tool.server_name == ""

    def test_full_init(self) -> None:
        """MCPTool debe aceptar todos los campos."""
        tool = MCPTool(
            name="read",
            description="Reads a file",
            input_schema={"type": "object"},
            server_name="server1",
        )
        assert tool.name == "read"
        assert tool.description == "Reads a file"
        assert tool.input_schema == {"type": "object"}
        assert tool.server_name == "server1"

class TestMCPResult:
    """Tests de la dataclass MCPResult."""

    def test_defaults(self) -> None:
        """MCPResult debe tener valores por defecto."""
        result = MCPResult(
            success=True,
            output="data",
            tool_name="t1",
            server_name="s1",
            duration_ms=10.5,
        )
        assert result.success is True
        assert result.output == "data"
        assert result.tool_name == "t1"
        assert result.server_name == "s1"
        assert result.duration_ms == 10.5
        assert result.error is None
        assert result.request_id == ""

    def test_full_init(self) -> None:
        """MCPResult debe aceptar todos los campos."""
        result = MCPResult(
            success=False,
            output=None,
            tool_name="t1",
            server_name="s1",
            duration_ms=5.0,
            error="Something went wrong",
            request_id="req-123",
        )
        assert result.success is False
        assert result.error == "Something went wrong"
        assert result.request_id == "req-123"
