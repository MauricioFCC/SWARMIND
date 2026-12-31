"""Configuracion, constantes y errores de ``llama_swap_manager``.

WHAT: alias ``LlamaSwapConfig``, defaults re-exportados, endpoints y ``resolve_config``.
WHY: separar datos/errores de la fachada SP-18 sin duplicar el SSOT.
WHERE: importado por ``llama_swap_manager`` y sus mixins.
"""

from __future__ import annotations

from harness.model_router.backend_config import (
    DEFAULT_POLL_INTERVAL_S,
    DEFAULT_RETRY_ATTEMPTS,
    DEFAULT_RETRY_BACKOFF_S,
    DEFAULT_START_TIMEOUT_S,
    BackendConfig,
)

#: Alias retrocompatible: llamadores/tests usaban ``LlamaSwapConfig``.
LlamaSwapConfig = BackendConfig

#: Defaults re-exportados desde el SSOT (compat de imports historicos).
START_TIMEOUT_S = DEFAULT_START_TIMEOUT_S
POLL_INTERVAL_S = DEFAULT_POLL_INTERVAL_S
RETRY_ATTEMPTS = DEFAULT_RETRY_ATTEMPTS
RETRY_BACKOFF_S = DEFAULT_RETRY_BACKOFF_S

#: Endpoints OpenAI-compatibles y propios de llama-swap.
MODELS_PATH = "/v1/models"
CHAT_COMPLETIONS_PATH = "/v1/chat/completions"
RUNNING_PATH = "/running"
HEALTH_PATH = "/health"
UNLOAD_PATH = "/api/models/unload"

#: Timeout del health check (debe ser corto: se llama en cada arranque).
HEALTH_TIMEOUT_S = 3.0
#: Tokens del precalentamiento (solo fuerza la carga del modelo, no genera).
WARM_MAX_TOKENS = 1
#: Base del crecimiento exponencial del backoff (``base * 2**intento``).
_BACKOFF_GROWTH = 2
#: Endpoints de diagnostico que cuentan como readiness (en orden de sondeo).
_READINESS_PROBES = (HEALTH_PATH, RUNNING_PATH)


class LlamaSwapError(RuntimeError):
    """Error de comunicacion o ciclo de vida con llama-swap.

    El mensaje incluye contexto accionable WHAT (que fallo), WHY (causa) y
    WHERE (endpoint o launcher).
    """


def resolve_config() -> BackendConfig:
    """Resuelve la config del backend desde el entorno (SSOT backend_config).

    Returns:
        BackendConfig con base_url/launcher/timeouts/retry efectivos.

    Raises:
        ValueError: Si una combinacion de entorno viola las invariantes.
    """
    return BackendConfig.from_env()
