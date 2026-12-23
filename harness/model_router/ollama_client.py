"""Cliente HTTP del backend local del harness (URL base desde ``BackendConfig``).

NOTA DE MIGRACION: este modulo conserva el nombre ``ollama_client`` y la
clase :class:`OllamaClient` (los llamadores y los tests dependen de ambos),
pero desde 2026 habla la API **OpenAI-compatible** ``/v1`` que exponen
Ollama, llama-server y llama-swap, en lugar de la API nativa ``/api/*``.
Cambiar el protocolo por dentro (patron hexagonal) mantiene el contrato
publico.

Metodos migrados a ``/v1``:

* ``is_available`` y ``list_models`` usan ``GET /v1/models``.
* ``generate`` y ``chat`` usan ``POST /v1/chat/completions``.
* ``capabilities`` devuelve metadatos deterministas (OpenAI no expone
  ``/api/show``).
* ``loaded_models`` usa ``GET /running`` de llama-swap (best-effort).

Los helpers de ciclo de vida no tienen un endpoint OpenAI estandar:

* ``warm`` usa ``POST /v1/chat/completions`` con ``max_tokens=1`` y
  ``stream=False``: fuerza la carga del modelo en llama-swap/llama-server
  (que no exponen ``/api/generate``) y funciona igual sobre Ollama.
* ``unload`` intenta ``POST /api/models/unload/<model>`` (llama-swap) y cae
  a la API nativa de Ollama (``/api/generate`` con ``keep_alive=0``).
* ``embed`` y ``pull`` conservan su endpoint (``/v1/embeddings`` y
  ``/api/pull``) porque OpenAI no define equivalentes al pull.

La opcion ``think`` se traduce a ``chat_template_kwargs.enable_thinking``
(llama.cpp la respeta) sin perder el campo nativo ``think`` de Ollama.

Toda la comunicacion pasa por ``_request``, que centraliza la gestion de
errores HTTP y traduce cualquier ``requests.RequestException`` (incluidos
``InvalidURL``, ``SSLError``, ``TooManyRedirects``, ``ChunkedEncodingError``
y demas subclases) a :class:`OllamaError` con contexto WHAT+WHY+WHERE.
"""


from __future__ import annotations

import logging
import re  # noqa: F401

import requests  # noqa: F401

from harness.model_router.backend_config import BackendConfig
from harness.model_router.ollama_client_inference import _OllamaClientInferenceMixin
from harness.model_router.ollama_client_protocol import (  # noqa: F401
    _THINK_BLOCK_RE,
    _THINK_TAG_RE,
    _THINKING_LABEL_RE,
    AVAILABILITY_TIMEOUT,
    BACKEND_NAME,
    CHAT_COMPLETIONS_PATH,
    CHAT_TEMPLATE_KWARGS,
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
    EMBEDDING_ENCODING_FORMAT,
    EMBEDDINGS_PATH,
    ENABLE_THINKING,
    GENERATE_PATH,
    MODELS_PATH,
    MODELS_UNLOAD_PATH,
    OPTION_ALIASES,
    RUNNING_PATH,
    THINK_OPTION,
    UNLOAD_KEEP_ALIVE,
    WARM_MAX_TOKENS,
    WARM_PROMPT,
    OllamaError,
    _apply_options,
    _apply_think_option,
    _AssistantMessage,
    _build_error,
    _extract_message_content,
    _parse_running_models,
    _strip_thinking_wrappers,
)
from harness.model_router.ollama_client_transport import _OllamaClientTransportMixin

logger = logging.getLogger(__name__)

#: Residencia por defecto de un modelo en VRAM. "0" = descarga inmediata.
DEFAULT_KEEP_ALIVE = "0"


class OllamaClient(_OllamaClientInferenceMixin, _OllamaClientTransportMixin):
    """Cliente HTTP hacia la API REST del backend local (Ollama/llama-swap).

    La URL base sale del SSOT ``BackendConfig`` (``SWARMIND_LOCAL_BASE_URL``),
    de modo que no hay endpoint hardcodeado ni duplicado.

    Args:
        base_url: URL base del backend local; None resuelve
            ``BackendConfig.from_env().base_url`` en cada instancia (permite
            que el entorno cambie el default sin reimportar el modulo).
        timeout: Timeout en segundos para cada peticion HTTP.
    """

    def __init__(self, base_url: str | None = None, timeout: float = DEFAULT_TIMEOUT) -> None:
        """Inicializa el cliente resolviendo la URL base del SSOT y normalizandola.

        Args:
            base_url: URL base explicita; None usa ``BackendConfig.from_env()``.
            timeout: Timeout en segundos para cada peticion HTTP.
        """
        resolved = base_url if base_url is not None else BackendConfig.from_env().base_url
        self._base_url = resolved.rstrip("/")
        self._timeout = timeout
        self._tags_cache: tuple[float, list[str]] | None = None
        self._last_reasoning_content: str | None = None

    @property
    def last_reasoning_content(self) -> str | None:
        """Razonamiento crudo de la ultima generacion (o None si no hubo).

        Se puebla en ``generate``/``chat`` con el ``reasoning_content`` tal
        cual lo envio el backend, sin limpiar. Permite al llamador recuperar
        el CoT cuando el texto devuelto se limpio o quedo vacio.

        Returns:
            ``reasoning_content`` crudo de la ultima respuesta; None si aun
            no se genero nada.
        """
        return self._last_reasoning_content
