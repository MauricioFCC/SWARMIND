"""llama_swap_manager.py — ciclo de vida de llama.cpp/llama-swap (:11434).

WHAT: garantiza que el backend local (llama-swap, que a su vez lanza
``llama-server`` por modelo) este arriba y sirva el modelo que el harness
necesita, hablando protocolo OpenAI en ``http://127.0.0.1:11434``. Expone
``ensure_running`` (arranca el backend si cayo, single-flight e idempotente),
``ensure_model`` (arranca + hace swap/precalienta el modelo pedido),
``is_ready`` (readiness sobre ``/health`` o ``/running``) y ``unload_all``
(libera VRAM).
WHY: el backend puede no estar arriba (PC recien encendido, proceso caido) y
el harness debe poder subirlo solo; y como en 8GB dos modelos no caben, el
swap de llama-swap + el gate de VRAM evitan la colision/TDR historica
(VIDEO_TDR_FAILURE 0x116). Un ``threading.Lock`` de clase serializa el
arranque (elimina el race TOCTOU de doble spawn) y un retry con backoff
exponencial + jitter absorbe los arranques lentos del proxy. El autostart de
sesion cubre el caso normal y este manager el caso degradado.
WHERE: ``LocalExecutor`` (antes de generar), ``run.py`` (composicion) y
``scripts/llama_boot.py`` (autostart). La config (URL, launcher, timeouts y
politica de retry) se resuelve via ``backend_config.BackendConfig.from_env()``
(SSOT) para no duplicar defaults.
"""


from __future__ import annotations

import logging
import random  # noqa: F401
import threading  # noqa: F401
import time  # noqa: F401
from pathlib import Path  # noqa: F401

import requests  # noqa: F401

from harness.model_router.backend_config import (
    DEFAULT_BASE_URL,
    DEFAULT_LAUNCHER,
    DEFAULT_POLL_INTERVAL_S,
    DEFAULT_RETRY_ATTEMPTS,
    DEFAULT_RETRY_BACKOFF_S,
    DEFAULT_START_TIMEOUT_S,
    ENV_BASE_URL,
    ENV_BASE_URL_LEGACY,
    ENV_LAUNCHER,
    BackendConfig,
)
from harness.model_router.backend_launcher import (  # noqa: F401
    BackendLaunchError,
    build_launch_command,
    spawn_detached,
)
from harness.model_router.llama_swap_config import (  # noqa: F401
    _BACKOFF_GROWTH,
    _READINESS_PROBES,
    CHAT_COMPLETIONS_PATH,
    HEALTH_PATH,
    HEALTH_TIMEOUT_S,
    MODELS_PATH,
    RUNNING_PATH,
    UNLOAD_PATH,
    WARM_MAX_TOKENS,
    LlamaSwapError,
    resolve_config,
)
from harness.model_router.llama_swap_transport import _LlamaSwapTransportMixin
from harness.model_router.llama_swap_warm import _LlamaSwapWarmMixin
from harness.model_router.request_governor import RequestGovernor  # noqa: F401

logger = logging.getLogger("harness.model_router.llama_swap_manager")

#: Re-export intencional del SSOT: mantiene imports historicos de compatibilidad
#: (tests/llamadores referencian estos nombres desde este modulo).
__all__ = [
    "DEFAULT_BASE_URL",
    "DEFAULT_LAUNCHER",
    "ENV_BASE_URL",
    "ENV_BASE_URL_LEGACY",
    "ENV_LAUNCHER",
    "BackendConfig",
    "LlamaSwapConfig",
    "LlamaSwapError",
    "LlamaSwapManager",
    "resolve_config",
]

#: Alias retrocompatible: llamadores/tests usaban ``LlamaSwapConfig``.
LlamaSwapConfig = BackendConfig

#: Defaults re-exportados desde el SSOT (compat de imports historicos).
START_TIMEOUT_S = DEFAULT_START_TIMEOUT_S
POLL_INTERVAL_S = DEFAULT_POLL_INTERVAL_S
RETRY_ATTEMPTS = DEFAULT_RETRY_ATTEMPTS
RETRY_BACKOFF_S = DEFAULT_RETRY_BACKOFF_S


class LlamaSwapManager(_LlamaSwapWarmMixin, _LlamaSwapTransportMixin):
    """Gestiona el ciclo de vida del backend local llama.cpp/llama-swap.

    Args:
        config: Configuracion del backend (None = resolver del entorno).
    """
