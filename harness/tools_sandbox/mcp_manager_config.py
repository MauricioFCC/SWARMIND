"""Tipos y validacion de configuracion de servidores MCP.

WHAT: ``MCPConfigError`` y ``MCPServerConfig`` con validacion transporte/endpoint.
WHY: separar el contrato de datos de la fachada ``mcp_manager`` (SP-18).
WHERE: importado por ``mcp_manager`` y sus mixins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

_DEFAULT_CACHE_TTL = 60  # seconds

#: Transportes soportados por un servidor MCP.
_VALID_TRANSPORTS: tuple[str, ...] = ("http", "stdio")
#: Ubicación de la validación de transporte (para mensajes WHAT/WHY/WHERE).
_CONFIG_WHERE = "harness/tools_sandbox/mcp_manager.py::MCPServerConfig.__post_init__"

class MCPConfigError(ValueError):
    """Error de configuración de un servidor MCP (transporte/endpoint inválido).

    Subclase de ``ValueError`` para que el llamador pueda capturar el tipo
    específico o un ``ValueError`` genérico. El mensaje siempre incluye
    WHAT (qué falta), WHY (por qué es obligatorio) y WHERE (dónde se valida).
    """

@dataclass
class MCPServerConfig:
    """Configuración de un servidor MCP con transporte dual (http/stdio).

    - Transporte ``http``: el servidor se alcanza por red en ``url``.
    - Transporte ``stdio``: el servidor se lanza como subproceso
      ``command`` + ``args`` con ``env`` extra (ej. REA:
      ``npx -y rea-agents@latest mcp``).

    Attributes:
        name: Nombre único del servidor.
        url: URL del servidor (obligatoria si ``transport == "http"``).
        description: Descripción legible.
        tools: Nombres de herramientas que expone el servidor.
        enabled: Si se auto-conecta al cargar.
        install_hint: Cómo instalar/registrar el servidor.
        transport: ``"http"`` (red) o ``"stdio"`` (subproceso).
        command: Ejecutable a lanzar (obligatorio si ``transport == "stdio"``).
        args: Argumentos del ejecutable ``command``.
        env: Variables de entorno extra para el subproceso stdio.

    Raises:
        MCPConfigError: si ``transport`` es desconocido, si ``stdio`` no
            define ``command`` o si ``http`` no define ``url``.
    """

    name: str
    url: str = ""
    description: str = ""
    tools: list[str] = field(default_factory=list)
    enabled: bool = False
    install_hint: str = ""
    transport: Literal["http", "stdio"] = "http"
    command: str = ""
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Valida la coherencia transporte ↔ endpoint con WHAT/WHY/WHERE.

        Raises:
            MCPConfigError: si falta el endpoint exigido por el transporte.
        """
        if self.transport not in _VALID_TRANSPORTS:
            raise MCPConfigError(
                f"WHAT: transport '{self.transport}' desconocido "
                f"(esperado uno de {list(_VALID_TRANSPORTS)}) para el servidor "
                f"'{self.name}'; WHY: el manager solo sabe conectar http o stdio; "
                f"WHERE: {_CONFIG_WHERE}."
            )
        if self.transport == "stdio":
            if not self.command or not self.command.strip():
                raise MCPConfigError(
                    f"WHAT: 'command' es obligatorio para transport='stdio' "
                    f"(servidor '{self.name}'); WHY: un servidor stdio corre como "
                    f"subproceso y necesita un ejecutable que lanzar; "
                    f"WHERE: {_CONFIG_WHERE}."
                )
        elif not self.url or not self.url.strip():
            raise MCPConfigError(
                f"WHAT: 'url' es obligatorio para transport='http' "
                f"(servidor '{self.name}'); WHY: un servidor http se alcanza por "
                f"red en una URL; WHERE: {_CONFIG_WHERE}."
            )

    def is_stdio(self) -> bool:
        """Indica si el servidor usa transporte stdio (subproceso).

        Returns:
            True si ``transport == "stdio"``; False si es http.
        """
        return self.transport == "stdio"
