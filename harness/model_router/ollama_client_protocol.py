"""Protocolo HTTP y helpers puros del cliente local OpenAI-compatible.

WHAT: constantes de endpoints, parseo de respuestas y errores de ``ollama_client``.
WHY: deja la fachada dentro del limite de lineas sin ciclos de imports.
WHERE: importado por la fachada y sus mixins de transporte e inferencia.
"""

from __future__ import annotations

import re
from typing import Any, NamedTuple

from harness.model_router.backend_config import BackendConfig

#: URL base del backend local derivada del SSOT ``BackendConfig`` (ADR-0098).
#: Lee ``SWARMIND_LOCAL_BASE_URL`` (alias legacy ``SWARMIND_LLAMA_BASE_URL``) o
#: cae al default local ``http://127.0.0.1:11434``. Se conserva el nombre
#: publico historico del contrato.
DEFAULT_BASE_URL = BackendConfig.from_env().base_url
DEFAULT_TIMEOUT = 60.0
#: Residencia por defecto de un modelo en VRAM. "0" = descarga inmediata.
#: En 8GB la residencia acumulada es riesgo de TDR/OOM (BSOD 0x116 2026-10-01):
#: el manifiesto de flota declara "0" en TODOS los tiers; este default lo
#: refleja. Para warm explicito, pasar keep_alive="5m" en la llamada.
DEFAULT_KEEP_ALIVE = "0"
AVAILABILITY_TIMEOUT = 2.0
UNLOAD_KEEP_ALIVE = 0

#: Endpoints OpenAI-compatibles (Ollama /v1, llama-server, llama-swap).
MODELS_PATH = "/v1/models"
CHAT_COMPLETIONS_PATH = "/v1/chat/completions"
EMBEDDINGS_PATH = "/v1/embeddings"
#: Formato de codificacion de embeddings de la API OpenAI ("float" | "base64").
EMBEDDING_ENCODING_FORMAT = "float"
#: Endpoint informativo de llama-swap: modelos cargados en memoria.
RUNNING_PATH = "/running"
#: Identificador del backend que reporta capabilities() (OpenAI no expone show).
BACKEND_NAME = "openai-compatible"
#: Traduccion de opciones Ollama a su campo OpenAI equivalente en el body.
OPTION_ALIASES: dict[str, str] = {"num_predict": "max_tokens"}
#: Endpoint nativo de Ollama (solo como fallback de ``unload``).
GENERATE_PATH = "/api/generate"
#: Endpoint propio de llama-swap para descargar un modelo concreto.
MODELS_UNLOAD_PATH = "/api/models/unload"
#: Warm: un token basta para forzar la carga, no para generar contenido util.
WARM_MAX_TOKENS = 1
#: Prompt minimo del warm (algunos backends ignoran cuerpos vacios).
WARM_PROMPT = "."
#: La opcion nativa `think` de Ollama y su traduccion para llama.cpp.
THINK_OPTION = "think"
CHAT_TEMPLATE_KWARGS = "chat_template_kwargs"
ENABLE_THINKING = "enable_thinking"

#: Envoltorios de razonamiento que se limpian del fallback `reasoning_content`.
_THINK_BLOCK_RE = re.compile(r"<think\b[^>]*>.*?</think\s*>", re.DOTALL | re.IGNORECASE)
_THINK_TAG_RE = re.compile(r"</?think\b[^>]*>", re.IGNORECASE)
_THINKING_LABEL_RE = re.compile(r"^\s*Thinking Process:[ \t]*", re.IGNORECASE)

class _AssistantMessage(NamedTuple):
    """Texto del asistente separado del razonamiento crudo del backend.

    Attributes:
        text: Contenido a devolver al llamador (``content`` o el
            ``reasoning_content`` limpio de envoltorios).
        reasoning_content: ``reasoning_content`` crudo tal cual llego;
            "" si el backend no lo envio.
    """

    text: str
    reasoning_content: str


def _build_error(what: str, why: str, where: str) -> OllamaError:
    """Construye un OllamaError con mensaje que incluye contexto WHAT+WHY+WHERE.

    Args:
        what: Descripcion de que fallo.
        why: Causa raiz del fallo.
        where: Endpoint y metodo HTTP donde ocurrio.

    Returns:
        Excepcion OllamaError lista para lanzar.
    """
    return OllamaError(f"{what} | why: {why} | where: {where}")


def _strip_thinking_wrappers(text: str) -> str:
    """Quita los envoltorios de pensamiento del ``reasoning_content``.

    Los modelos Qwen3.x devuelven el CoT en ``reasoning_content`` y a veces
    lo envuelven en ``<think>...</think>`` o lo prefijan con
    ``Thinking Process:``. Ese envoltorio no es la respuesta: se elimina
    (bloque completo y etiquetas sueltas) antes de exponer el texto. Si el
    CoT no tenia envoltorio, se devuelve intacto.

    Args:
        text: Razonamiento crudo del backend.

    Returns:
        Texto sin bloques ``<think>...</think>``, sin etiquetas ``think``
        sueltas y sin el prefijo ``Thinking Process:``; "" si todo el
        contenido era un envoltorio.
    """
    cleaned = _THINK_BLOCK_RE.sub("", text)
    cleaned = _THINK_TAG_RE.sub("", cleaned)
    cleaned = _THINKING_LABEL_RE.sub("", cleaned)
    return cleaned.strip()


def _extract_message_content(data: dict[str, Any], endpoint: str, model: str) -> _AssistantMessage:
    """Extrae el texto del asistente y su razonamiento del formato OpenAI.

    Usa ``choices[0].message.content`` y, si viene vacio, cae a
    ``reasoning_content`` (mismo patron que ``unsloth_client``): los modelos
    Qwen3.5 con modo pensamiento devuelven el CoT en ``reasoning_content`` y
    dejan ``content`` vacio mientras el presupuesto se agota en el ``<think>``;
    sin este fallback la salida se veia vacia y el harness descartaba el
    resultado local. El ``reasoning_content`` se limpia de sus envoltorios
    (ver ``_strip_thinking_wrappers``); si tras limpiar queda vacio se
    devuelve el crudo para que el llamador decida.

    Args:
        data: JSON de respuesta de ``/v1/chat/completions``.
        endpoint: Endpoint HTTP consultado (contexto de error).
        model: Modelo consultado (contexto de error).

    Returns:
        ``_AssistantMessage`` con el texto a devolver y el
        ``reasoning_content`` crudo ("" si el backend no lo envio).

    Raises:
        OllamaError: Si la respuesta no trae ``choices[0].message``.
    """
    message = _extract_message(data, endpoint, model)
    content = message.get("content") or ""
    reasoning = str(message.get("reasoning_content") or "")
    if content:
        return _AssistantMessage(str(content), reasoning)
    return _AssistantMessage(_strip_thinking_wrappers(reasoning) or reasoning, reasoning)


def _extract_message(
    data: dict[str, Any], endpoint: str, model: str
) -> dict[str, Any]:
    """Obtiene ``choices[0].message`` como dict o lanza error accionable.

    Args:
        data: JSON de respuesta de ``/v1/chat/completions``.
        endpoint: Endpoint HTTP consultado (contexto de error).
        model: Modelo consultado (contexto de error).

    Returns:
        El mensaje del asistente como dict.

    Raises:
        OllamaError: Si falta ``choices[0].message`` o no es un objeto.
    """
    try:
        message = data["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise _build_error(
            "Respuesta OpenAI sin choices[0].message", str(exc), f"{endpoint} (model={model})"
        ) from exc
    if not isinstance(message, dict):
        raise _build_error(
            "Respuesta OpenAI sin choices[0].message",
            "message no es un objeto",
            f"{endpoint} (model={model})",
        )
    return message


def _apply_think_option(body: dict[str, Any], value: Any) -> None:
    """Traduce la opcion ``think`` al campo que respeta cada backend.

    ``think`` es la opcion nativa de Ollama; llama-server/llama.cpp la
    ignora y solo respeta ``chat_template_kwargs.enable_thinking``. Se
    escriben AMBOS: Ollama obedece ``think`` y llama.cpp obedece
    ``chat_template_kwargs``, sin romper a ninguno.

    Args:
        body: Body a completar; se muta ``think`` y ``chat_template_kwargs``.
        value: Valor booleano solicitado para el razonamiento.
    """
    body[THINK_OPTION] = value
    kwargs = body.get(CHAT_TEMPLATE_KWARGS)
    if not isinstance(kwargs, dict):
        kwargs = {}
    kwargs[ENABLE_THINKING] = bool(value)
    body[CHAT_TEMPLATE_KWARGS] = kwargs


def _apply_options(body: dict[str, Any], options: dict[str, Any] | None) -> None:
    """Fusiona opciones tipo Ollama en un body OpenAI-compatible.

    OpenAI no conoce ``num_ctx``/``num_gpu``/``keep_alive``: viajan como
    campos extra que llama-server/llama-swap ignoran y Ollama respeta.
    ``num_predict`` se traduce al campo estandar ``max_tokens`` y ``think``
    se traduce a ``chat_template_kwargs.enable_thinking`` conservando
    ``think`` para Ollama nativo.

    Args:
        body: Body a completar; se mutan solo las claves presentes.
        options: Opciones del llamador; None o {} no hace nada.
    """
    if not options:
        return
    for key, value in options.items():
        if key == THINK_OPTION:
            _apply_think_option(body, value)
            continue
        body[OPTION_ALIASES.get(key, key)] = value


def _parse_running_models(data: object) -> list[str]:
    """Normaliza las variantes de ``GET /running`` de llama-swap a nombres.

    llama-swap ha devuelto tres formas: ``{"running": ["m1"]}``,
    ``{"running": [{"model": "m1", "state": "ready"}]}`` y ``{"model": "m1"}``.

    Args:
        data: JSON devuelto por ``GET /running`` (puede no ser dict).

    Returns:
        Nombres de modelo cargados; [] si el formato viene vacio o ajeno.
    """
    if not isinstance(data, dict):
        return []
    running = data.get("running")
    if isinstance(running, list):
        names: list[str] = []
        for item in running:
            if isinstance(item, str) and item:
                names.append(item)
            elif isinstance(item, dict) and item.get("model"):
                names.append(str(item["model"]))
        return names
    model = data.get("model")
    return [str(model)] if isinstance(model, str) and model else []

class OllamaError(RuntimeError):
    """Error de comunicacion con la API de Ollama.

    El mensaje incluye contexto accionable: WHAT (que fallo), WHY (causa)
    y WHERE (endpoint HTTP).
    """
