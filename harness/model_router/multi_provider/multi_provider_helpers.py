"""Helpers privados de ejecucion multi-proveedor (sin estado).

Extraidos de ``execution.py`` para mantener el modulo por debajo de 500
lineas (AGR): resolucion de max_tokens y resultados de error reutilizables.
"""

from __future__ import annotations

from harness.model_router.multi_provider_types import (
    MAX_TOKENS_BY_AGENT,
    ExecutionResult,
    ProviderConfig,
)


def resolve_max_tokens(agent_role: str, max_tokens: int | None) -> int:
    """Resuelve el límite de tokens: override explícito o tabla por rol.

    Args:
        agent_role: Rol del agente solicitante.
        max_tokens: Override explícito o None.

    Returns:
        Límite de tokens de salida a usar.
    """
    if max_tokens is not None:
        return max_tokens
    return MAX_TOKENS_BY_AGENT.get(agent_role, MAX_TOKENS_BY_AGENT["*"])


def missing_api_key_result(
    config: ProviderConfig, provider_name: str, model: str
) -> ExecutionResult:
    """Construye el error de API key ausente para un proveedor.

    Args:
        config: Configuración del proveedor.
        provider_name: Nombre del proveedor.
        model: Modelo solicitado.

    Returns:
        ExecutionResult fallido con reason WHAT/WHY/WHERE.
    """
    return ExecutionResult(
        success=False,
        output="",
        source="cloud",
        model=model,
        duration_ms=0,
        error=(
            f"API key '{config.api_key_env}' no configurada para "
            f"provider '{provider_name}'. "
            "WHY: La variable de entorno debe estar definida. "
            "WHERE: _execute_on_provider"
        ),
        provider=provider_name,
    )


def unhandled_error_result(
    provider_name: str, model: str, exc: Exception
) -> ExecutionResult:
    """Construye el error de excepción no manejada en el handler.

    Args:
        provider_name: Nombre del proveedor.
        model: Modelo solicitado.
        exc: Excepción capturada.

    Returns:
        ExecutionResult fallido con el detalle de la excepción.
    """
    return ExecutionResult(
        success=False,
        output="",
        source="cloud",
        model=model,
        duration_ms=0,
        error=f"Unhandled error in {provider_name}: {exc}",
        provider=provider_name,
    )
