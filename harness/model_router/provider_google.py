"""Executor de Google Gemini y sus helpers de respuesta/error.

Extraido de ``provider_executors.py`` para mantener ese modulo por debajo de
500 lineas (AGR). ``provider_executors`` re-exporta ``execute_google``.
"""
from __future__ import annotations

from typing import Any

from harness.model_router.multi_provider_types import ExecutionResult, ProviderConfig


def execute_google(
    self: Any,
    config: ProviderConfig,
    api_key: str,
    model: str,
    prompt: str,
    max_tokens: int,
) -> ExecutionResult:
    """Ejecuta contra la API de Google Gemini.

    Args:
        config: Configuracion del proveedor.
        api_key: API key de Google.
        model: Modelo (ej: "gemini-1.5-pro").
        prompt: Prompt de entrada.
        max_tokens: Maximo de tokens de salida.

    Returns:
        ExecutionResult con la respuesta.
    """
    import requests

    try:
        return _google_request_result(
            requests, config, api_key, model, prompt, max_tokens
        )
    except requests.exceptions.HTTPError as exc:
        return _google_http_error(model, exc)
    except Exception as exc:  # noqa: BLE001
        return _google_generic_error(model, exc)


def _google_request_result(
    requests: Any, config: ProviderConfig, api_key: str,
    model: str, prompt: str, max_tokens: int,
) -> ExecutionResult:
    """Envía la petición a Gemini y construye el resultado exitoso.

    Args:
        requests: Módulo requests inyectado.
        config: Configuración del proveedor.
        api_key: API key de Google.
        model: Modelo Gemini.
        prompt: Prompt de entrada.
        max_tokens: Máximo de tokens de salida.

    Returns:
        ExecutionResult exitoso con el contenido agregado.
    """
    base_url = config.base_url.rstrip("/")
    timeout_s = config.timeout_ms / 1000.0
    url = f"{base_url}/v1/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": max_tokens},
    }
    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    headers.update(config.headers_extra)
    resp = requests.post(url, json=payload, headers=headers, timeout=timeout_s)
    resp.raise_for_status()
    data = resp.json()
    return _google_success_result(model, _google_content(data), data)


def _google_content(data: dict[str, Any]) -> str:
    """Concatena los textos de ``candidates[0].content.parts``.

    Args:
        data: Respuesta JSON de Gemini.

    Returns:
        Texto agregado de todas las partes de la primera candidata.
    """
    content = ""
    candidates = data.get("candidates", [])
    if candidates:
        content_parts = candidates[0].get("content", {}).get("parts", [])
        for part in content_parts:
            content += part.get("text", "")
    return content


def _google_success_result(
    model: str, content: str, data: dict[str, Any]
) -> ExecutionResult:
    """Construye el ExecutionResult exitoso de Gemini.

    Args:
        model: Modelo Gemini usado.
        content: Texto agregado de la respuesta.
        data: Respuesta JSON de Gemini.

    Returns:
        ExecutionResult exitoso con tokens de uso.
    """
    usage = data.get("usageMetadata", {})
    total_tokens = usage.get("totalTokenCount", 0)
    return ExecutionResult(
        success=True, output=content, source="cloud", model=model,
        duration_ms=0.0, tokens_used=total_tokens,
    )


def _google_http_error(model: str, exc: Exception) -> ExecutionResult:
    """Construye el error HTTP de Gemini a partir de la excepción.

    Args:
        model: Modelo Gemini usado.
        exc: Excepción HTTP capturada.

    Returns:
        ExecutionResult fallido con detalle de la API.
    """
    response = getattr(exc, "response", None)
    status = response.status_code if response is not None else 0
    detail = ""
    if response is not None:
        try:
            err = response.json()
            detail = err.get("error", {}).get("message", str(err))
        except Exception:  # noqa: BLE001
            detail = response.text[:200]
    return ExecutionResult(
        success=False, output="", source="cloud", model=model, duration_ms=0.0,
        error=(
            f"Google Gemini HTTP {status}: {detail}. "
            "WHY: La API de Gemini rechazo la solicitud. "
            "WHERE: _execute_google"
        ),
    )


def _google_generic_error(model: str, exc: Exception) -> ExecutionResult:
    """Construye el error genérico de comunicación con Gemini.

    Args:
        model: Modelo Gemini usado.
        exc: Excepción capturada.

    Returns:
        ExecutionResult fallido con el detalle de la excepción.
    """
    return ExecutionResult(
        success=False, output="", source="cloud", model=model, duration_ms=0.0,
        error=(
            f"Google Gemini error: {exc}. "
            "WHY: Fallo en la comunicacion con Gemini. "
            "WHERE: _execute_google"
        ),
    )
