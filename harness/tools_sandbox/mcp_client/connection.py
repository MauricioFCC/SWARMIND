"""Mixin de gestion de conexion para ``MCPClient``.

Extraido mecanicamente de ``mcp_client.py`` (regla AGR < 500 lineas).
Contiene los metodos de conexion (session-based y stateless 2026-07-28)
como mixin para que ``MCPClient`` (en ``core.py``) conserve la misma API
publica y privada sin cambios de logica ni de firmas.
"""
from __future__ import annotations

import logging
import os
import subprocess
from collections.abc import Callable
from typing import Any, cast

from .mcp_types import (
    DEFAULT_STATELESS_TIMEOUT,
    MCP_VERSION,
    STATELESS_DISCOVER_RPC,
)

logger = logging.getLogger("harness.tools_sandbox.mcp_client")

#: Ubicación lógica de las validaciones de conexión (mensajes WHAT/WHY/WHERE).
_CONNECTION_WHERE = "harness/tools_sandbox/mcp_client/connection.py"


class _ConnectionMixin:
    """Metodos de conexion/desconexion para ``MCPClient``."""

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def connect(self, server_url: str, timeout: int | None = None) -> bool:
        """
        Connect to an MCP server.

        Performs a handshake using the MCP initialize method to verify
        the server is running and compatible.

        Args:
            server_url: URL of the MCP server (e.g. http://localhost:3100).
            timeout: Optional connection timeout in seconds.

        Returns:
            True if connection succeeded.
        """
        url = server_url.rstrip("/")
        timeout_s = timeout or self._default_timeout
        result = self._initialize_request(url, timeout_s)
        if result is None:
            return False
        self._server_url = url
        self._connected = True
        self._stateless = False
        logger.info(
            "MCP connected to %s (server: %s)",
            url,
            result.get("result", {}).get("serverInfo", {}),
        )
        self._refresh_tools()
        return True

    def _initialize_payload(self) -> dict[str, Any]:
        """Construye el payload JSON-RPC de initialize con clientInfo.

        Returns:
            Payload de request JSON-RPC 2.0 para el handshake initialize.
        """
        return cast(dict[str, Any], self._make_request("initialize", {
            "protocolVersion": MCP_VERSION,
            "capabilities": {},
            "clientInfo": {
                "name": "harness-mcp-client",
                "version": "1.0.0",
            },
        }))

    def _post_jsonrpc(
        self, url: str, payload: dict[str, Any], timeout_s: float, method: str
    ) -> dict[str, Any]:
        """Envia un payload JSON-RPC por HTTP y retorna la respuesta decodificada.

        Args:
            url: URL normalizada del servidor.
            payload: Payload JSON-RPC a enviar.
            timeout_s: Timeout en segundos.
            method: Metodo JSON-RPC (para header Mcp-Method).

        Returns:
            Respuesta JSON decodificada (puede incluir campo ``error``).
        """
        import requests

        resp = requests.post(
            f"{url}/jsonrpc",
            json=payload,
            timeout=timeout_s,
            headers=self._http_headers(method),
        )
        resp.raise_for_status()
        return cast(dict[str, Any], resp.json())

    def _initialize_request(
        self, url: str, timeout_s: int
    ) -> dict[str, Any] | None:
        """Ejecuta el handshake initialize y retorna la respuesta JSON.

        Args:
            url: URL normalizada del servidor.
            timeout_s: Timeout de la peticion en segundos.

        Returns:
            Respuesta JSON-RPC o None si fallo import, red o JSON-RPC.
        """
        try:
            result = self._post_jsonrpc(
                url, self._initialize_payload(), timeout_s, "initialize"
            )
        except ImportError:
            logger.error("requests library required for MCP client. pip install requests")
            return None
        except Exception as exc:  # noqa: BLE001
            logger.error("MCP connection failed to %s: %s", url, exc)
            self._connected = False
            self._stateless = False
            return None
        if result.get("error"):
            logger.error("MCP initialize failed: %s", result["error"])
            return None
        return result

    def connect_stateless(
        self,
        server_url: str,
        timeout: float | None = None,
    ) -> bool:
        """
        Conecta a un servidor MCP usando el protocolo stateless (spec 2026-07-28).

        Descubre las capacidades del servidor mediante el RPC ``server/discover``.
        Cada request es self-describing (versión + capabilities en ``_meta``);
        no se requiere handshake ``initialize`` ni ``Mcp-Session-Id``.

        Args:
            server_url: URL del servidor MCP (ej. http://localhost:3100).
            timeout: Timeout de conexión en segundos; por defecto usa
                ``DEFAULT_STATELESS_TIMEOUT``.

        Returns:
            True si el servidor aceptó el descubrimiento stateless; False en
            caso contrario (red, HTTP o error JSON-RPC).

        Raises:
            No lanza excepciones: cualquier fallo se registra con logger y
            devuelve False (WHAT+WHY+WHERE en el mensaje).
        """
        return self._connect_stateless_impl(server_url, timeout)

    def _connect_stateless_impl(
        self, server_url: str, timeout: float | None
    ) -> bool:
        """Realiza el descubrimiento stateless y actualiza el estado del cliente.

        Args:
            server_url: URL del servidor MCP.
            timeout: Timeout de conexion en segundos o None.

        Returns:
            True si el descubrimiento fue exitoso; False en caso contrario.
        """
        url = server_url.rstrip("/")
        timeout_s = timeout if timeout is not None else DEFAULT_STATELESS_TIMEOUT
        result = self._stateless_discover(url, timeout_s)
        if result is None:
            self._connected = False
            self._stateless = False
            return False
        self._server_url = url
        self._connected = True
        self._stateless = True
        logger.info(
            "MCP stateless connected to %s (server: %s)",
            url,
            result.get("result", {}),
        )
        return True

    def _stateless_discover(
        self,
        server_url: str,
        timeout_s: float,
    ) -> dict[str, Any] | None:
        """
        Ejecuta el RPC stateless ``server/discover`` y devuelve la respuesta.

        Args:
            server_url: URL del servidor MCP ya normalizada (sin trailing slash).
            timeout_s: Timeout de la petición en segundos.

        Returns:
            La respuesta JSON-RPC completa si el descubrimiento fue exitoso;
            None si hubo error de red, HTTP o error JSON-RPC del servidor.
        """
        result = self._stateless_post(server_url, timeout_s)
        if result is None:
            return None
        if result.get("error"):
            logger.error(
                "MCP stateless discover failed for %s: %s",
                server_url,
                result["error"],
            )
            return None
        return result

    def _stateless_post(
        self, server_url: str, timeout_s: float
    ) -> dict[str, Any] | None:
        """Ejecuta el POST JSON-RPC de descubrimiento stateless.

        Args:
            server_url: URL normalizada del servidor.
            timeout_s: Timeout de la peticion en segundos.

        Returns:
            Respuesta JSON-RPC o None si fallo import, red o HTTP.
        """
        try:
            payload = self._make_request(STATELESS_DISCOVER_RPC, {}, stateless=True)
            return self._post_jsonrpc(
                server_url, payload, timeout_s, STATELESS_DISCOVER_RPC
            )
        except ImportError:
            logger.error("requests library required for MCP client. pip install requests")
            return None
        except Exception as exc:  # noqa: BLE001
            logger.error("MCP stateless connect failed to %s: %s", server_url, exc)
            return None

    def connect_stdio(
        self, command: str, args: list[str] | None = None,
        env: dict[str, str] | None = None, *,
        runner: Callable[..., Any] | None = None,
    ) -> bool:
        """Lanza un servidor MCP con transporte stdio (subproceso).

        Ejemplo REA: ``connect_stdio("npx", ["-y", "rea-agents@latest", "mcp"])``.
        El ``runner`` es una dependencia inyectable (por defecto
        ``subprocess.Popen``) para testear sin lanzar procesos reales ni tocar
        la red.

        Alcance actual: deja el subproceso vivo y marca el transporte como
        ``stdio``; el framing JSON-RPC delimitado por saltos de línea sobre los
        pipes es un follow-up (``execute_tool`` sigue hablando HTTP). Se expone
        aquí para que la configuración dual sea operable de extremo a extremo.

        Args:
            command: Ejecutable a lanzar (ej. ``npx``).
            args: Argumentos del ejecutable (ej. ``["-y", "rea-agents@latest", "mcp"]``).
            env: Variables de entorno extra para el subproceso.
            runner: Callable compatible con ``subprocess.Popen``; por defecto
                ``subprocess.Popen`` (DI para tests sin red/procesos).

        Returns:
            True si el subproceso se lanzó; False si ``command`` está vacío o
            el lanzamiento falló (se registra con logger, sin excepción).
        """
        return self._connect_stdio_impl(command, args, env, runner)

    def _connect_stdio_impl(
        self, command: str, args: list[str] | None = None,
        env: dict[str, str] | None = None,
        runner: Callable[..., Any] | None = None,
    ) -> bool:
        """Valida el comando, lanza el subproceso stdio y actualiza el estado.

        Args:
            command: Ejecutable a lanzar.
            args: Argumentos del ejecutable.
            env: Variables de entorno extra.
            runner: Runner inyectable (compatible con ``subprocess.Popen``).
        """
        if not command or not command.strip():
            logger.error(
                "connect_stdio: WHAT='command' vacío; WHY=no hay ejecutable que "
                "lanzar; WHERE=%s::MCPClient.connect_stdio",
                _CONNECTION_WHERE,
            )
            return False
        proc = self._spawn_stdio(command, args, env, runner)
        if proc is None:
            return False
        self._stdio_proc = proc
        self._server_url = None
        self._stateless, self._connected = False, True
        self._transport = "stdio"
        logger.info("MCP stdio server launched: %s", " ".join([command, *(args or [])]))
        return True

    def _spawn_stdio(
        self, command: str, args: list[str] | None,
        env: dict[str, str] | None, runner: Callable[..., Any] | None,
    ) -> Any | None:
        """Lanza el subproceso stdio (adapter con DI del runner).

        Args:
            command: Ejecutable a lanzar.
            args: Argumentos del ejecutable.
            env: Variables de entorno extra (se fusionan sobre ``os.environ``).
            runner: Callable compatible con ``subprocess.Popen``; ``None`` usa ``subprocess.Popen``.

        Returns:
            El objeto proceso si se lanzó, ``None`` si falló (con log WHAT/WHY/WHERE).
        """
        spawn = runner if runner is not None else subprocess.Popen
        proc_env = {**os.environ, **env} if env else None
        argv = [command, *(args or [])]
        try:
            return spawn(
                argv,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=proc_env,
            )
        except (OSError, ValueError) as exc:
            self._record_spawn_error(command, exc)
            return None

    def _record_spawn_error(self, command: str, exc: Exception) -> None:
        """Registra el fallo de lanzamiento y restablece el estado de transporte.

        Args:
            command: Ejecutable que no se pudo lanzar.
            exc: Error de lanzamiento capturado.
        """
        logger.error(
            "connect_stdio: WHAT=falló el lanzamiento de '%s'; WHY=%s; "
            "WHERE=%s::MCPClient._spawn_stdio",
            command,
            exc,
            _CONNECTION_WHERE,
        )
        self._connected, self._transport = False, "http"

    def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        if self._connected and self._server_url:
            try:
                payload = self._make_request("shutdown", {})
                import requests

                requests.post(
                    f"{self._server_url}/jsonrpc",
                    json=payload,
                    timeout=5,
                    headers=self._http_headers("shutdown"),
                )
            except Exception as exc:  # noqa: BLE001
                logger.debug("MCP best-effort operation failed: %s", exc)

        if self._stdio_proc is not None:
            try:
                self._stdio_proc.terminate()
            except Exception as exc:  # noqa: BLE001
                logger.debug("MCP stdio terminate failed: %s", exc)
            self._stdio_proc = None

        self._connected = False
        self._stateless = False
        self._transport = "http"
        self._server_url = None
        self._tools_cache = []
        logger.info("MCP disconnected.")

    def is_connected(self) -> bool:
        """Check if the client is currently connected."""
        return self._connected
