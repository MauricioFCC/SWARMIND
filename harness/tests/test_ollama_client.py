"""Tests unitarios para OllamaClient (harness/model_router/ollama_client.py).

Escritos SOLO contra el contrato público (patrón test-writer): los módulos de
delegación local Ollama se están creando en paralelo y estos tests fijan el
comportamiento esperado; si la implementación no cumple el contrato, fallan.

Todos los tests corren con Ollama APAGADO: el transporte requests se mockea
a nivel de requests.request (intercepta también get/post) — cero llamadas
reales de red.
"""

from __future__ import annotations

from typing import Any

import pytest
import requests
from pytest_mock import MockerFixture

from harness.model_router.backend_config import BackendConfig
from harness.model_router.ollama_client import (
    DEFAULT_BASE_URL,
    DEFAULT_KEEP_ALIVE,
    DEFAULT_TIMEOUT,
    OllamaClient,
    OllamaError,
)


class _FakeResponse:
    """Respuesta HTTP simulada que emula requests.Response sin red real.

    Args:
        status_code: código HTTP de la respuesta.
        payload: diccionario que devolverá ``json()``.

    Attributes:
        status_code: código HTTP simulado.
        ok: True si el status es 2xx/3xx (compatible con requests.Response).
    """

    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self._payload = payload
        self.text = payload.get("text", "") if isinstance(payload, dict) else str(payload)

    @property
    def ok(self) -> bool:
        """True para status 2xx/3xx, igual que requests.Response."""
        return 200 <= self.status_code < 400

    def json(self) -> dict:
        """Devuelve el payload JSON simulado."""
        return self._payload

    def raise_for_status(self) -> None:
        """Lanza HTTPError para status >= 400, igual que requests.Response."""
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"HTTP {self.status_code}")

def _client() -> OllamaClient:
    """Crea un OllamaClient apuntando a la URL local por defecto."""
    return OllamaClient(base_url=DEFAULT_BASE_URL)

def _patch_transport(
    mocker: MockerFixture,
    response: _FakeResponse | None = None,
    error: Exception | None = None,
) -> Any:
    """Intercepta requests.request; cero llamadas reales a Ollama.

    Args:
        mocker: fixture de pytest-mock.
        response: respuesta simulada si el test espera éxito HTTP.
        error: excepción a lanzar si el test simula fallo de red.

    Returns:
        El mock del transporte requests para inspeccionar llamadas.
    """
    mock_request = mocker.patch("requests.request")
    if error is not None:
        mock_request.side_effect = error
    else:
        mock_request.return_value = response
    return mock_request

_HTTP_METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}

def _url_of(call: Any) -> str:
    """Extrae la URL de una llamada a requests (get/post/request).

    Args:
        call: objeto _Call de un MagicMock.

    Returns:
        La URL objetivo de la llamada.
    """
    args = call.args
    if not args:
        return call.kwargs.get("url", "")
    if len(args) >= 2 and args[0] in _HTTP_METHODS:
        return args[1]
    return args[0]

def test_default_constants_match_public_contract() -> None:
    """Las constantes públicas existen y la URL base deriva del SSOT BackendConfig."""
    assert DEFAULT_BASE_URL == BackendConfig.from_env().base_url
    assert DEFAULT_TIMEOUT == 60.0
    assert DEFAULT_KEEP_ALIVE == "0"

def test_env_local_base_url_changes_default(
    mocker: MockerFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SWARMIND_LOCAL_BASE_URL cambia la URL base por defecto del cliente."""
    monkeypatch.setenv("SWARMIND_LOCAL_BASE_URL", "http://127.0.0.1:9999")
    mock_request = _patch_transport(mocker, response=_FakeResponse(200, {"data": []}))
    assert OllamaClient().is_available() is True
    assert _url_of(mock_request.call_args).startswith("http://127.0.0.1:9999")

def test_is_available_returns_true_when_models_ok(mocker: MockerFixture) -> None:
    """is_available → True cuando GET /v1/models responde 200."""
    mock_request = _patch_transport(mocker, response=_FakeResponse(200, {"data": []}))
    assert _client().is_available() is True
    assert _url_of(mock_request.call_args).endswith("/v1/models")

def test_is_available_returns_false_on_connection_error(mocker: MockerFixture) -> None:
    """is_available → False cuando la conexión falla (ConnectionError)."""
    _patch_transport(
        mocker,
        error=requests.exceptions.ConnectionError("ollama down"),
    )
    assert _client().is_available() is False

def test_is_available_returns_false_on_timeout(mocker: MockerFixture) -> None:
    """is_available → False cuando la petición expira (Timeout)."""
    _patch_transport(mocker, error=requests.exceptions.Timeout("slow"))
    assert _client().is_available() is False

def test_list_models_extracts_ids_from_v1_models(mocker: MockerFixture) -> None:
    """list_models extrae los ids de modelo de GET /v1/models (data[].id)."""
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(
            200, {"data": [{"id": "llama3.2:3b"}, {"id": "qwen2.5:14b"}]}
        ),
    )
    names = _client().list_models()
    assert names == ["llama3.2:3b", "qwen2.5:14b"]
    assert _url_of(mock_request.call_args).endswith("/v1/models")

def test_generate_posts_single_user_message_and_returns_text(mocker: MockerFixture) -> None:
    """generate envía un mensaje user a /v1/chat/completions y devuelve el texto."""
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(200, {"choices": [{"message": {"content": "hola"}}]}),
    )
    result = _client().generate(model="llama3.2:3b", prompt="di hola")
    assert result == "hola"
    body = mock_request.call_args.kwargs["json"]
    assert body["model"] == "llama3.2:3b"
    assert body["messages"] == [{"role": "user", "content": "di hola"}]
    assert body["keep_alive"] == DEFAULT_KEEP_ALIVE
    assert body["stream"] is False
    assert _url_of(mock_request.call_args).endswith("/v1/chat/completions")

def test_generate_falls_back_to_reasoning_content_when_content_empty(
    mocker: MockerFixture,
) -> None:
    """generate devuelve reasoning_content si content viene vacio (Qwen3.5 think)."""
    _patch_transport(
        mocker,
        response=_FakeResponse(
            200,
            {"choices": [{"message": {"content": "", "reasoning_content": "CoT"}}]},
        ),
    )
    result = _client().generate(model="qwen3-5-4b-gguf-ud-q4-k-xl", prompt="di hola")
    assert result == "CoT"

def test_generate_strips_think_wrappers_from_reasoning_content(
    mocker: MockerFixture,
) -> None:
    """generate limpia <think>...</think> del fallback y deja el crudo accesible."""
    raw = "<think>pasos internos</think>La respuesta es 42"
    _patch_transport(
        mocker,
        response=_FakeResponse(
            200, {"choices": [{"message": {"content": "", "reasoning_content": raw}}]}
        ),
    )
    client = _client()
    assert client.generate(model="qwen3:4b", prompt="x") == "La respuesta es 42"
    assert client.last_reasoning_content == raw

def test_generate_strips_thinking_process_label(mocker: MockerFixture) -> None:
    """generate quita el prefijo 'Thinking Process:' del reasoning_content."""
    _patch_transport(
        mocker,
        response=_FakeResponse(
            200,
            {"choices": [{"message": {"content": "", "reasoning_content": "Thinking Process: listo"}}]},
        ),
    )
    assert _client().generate(model="qwen3:4b", prompt="x") == "listo"

def test_generate_returns_raw_reasoning_when_wrappers_leave_nothing(
    mocker: MockerFixture,
) -> None:
    """generate devuelve el crudo si limpiar los envoltorios no deja texto."""
    raw = "<think>solo pensamiento</think>"
    _patch_transport(
        mocker,
        response=_FakeResponse(
            200, {"choices": [{"message": {"content": "", "reasoning_content": raw}}]}
        ),
    )
    client = _client()
    assert client.generate(model="qwen3:4b", prompt="x") == raw
    assert client.last_reasoning_content == raw

def test_generate_exposes_last_reasoning_content_even_with_content(
    mocker: MockerFixture,
) -> None:
    """generate deja el reasoning_content crudo aunque content traiga la respuesta."""
    _patch_transport(
        mocker,
        response=_FakeResponse(
            200, {"choices": [{"message": {"content": "answer", "reasoning_content": "razono"}}]}
        ),
    )
    client = _client()
    assert client.generate(model="qwen3:4b", prompt="x") == "answer"
    assert client.last_reasoning_content == "razono"

def test_last_reasoning_content_is_none_before_generating() -> None:
    """last_reasoning_content es None mientras no se haya generado nada."""
    assert _client().last_reasoning_content is None

def test_generate_includes_images_when_provided(mocker: MockerFixture) -> None:
    """generate con images → el body incluye la lista de imágenes base64."""
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(200, {"choices": [{"message": {"content": "ok"}}]}),
    )
    _client().generate(model="llava:7b", prompt="describe", images=["aGVsbG8=", "d29ybGQ="])
    body = mock_request.call_args.kwargs["json"]
    assert body["images"] == ["aGVsbG8=", "d29ybGQ="]

def test_generate_omits_options_when_none(mocker: MockerFixture) -> None:
    """generate sin options → el body no incluye campos extra ni max_tokens."""
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(200, {"choices": [{"message": {"content": "ok"}}]}),
    )
    _client().generate(model="llama3.2:3b", prompt="x")
    body = mock_request.call_args.kwargs["json"]
    assert "max_tokens" not in body
    assert "num_ctx" not in body

def test_generate_forwards_options_when_provided(mocker: MockerFixture) -> None:
    """generate con options → num_predict a max_tokens y num_ctx como campo extra."""
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(200, {"choices": [{"message": {"content": "ok"}}]}),
    )
    opts = {"num_ctx": 8192, "num_predict": 256, "temperature": 0.2}
    _client().generate(model="llama3.2:3b", prompt="x", options=opts)
    body = mock_request.call_args.kwargs["json"]
    assert body["max_tokens"] == 256
    assert body["num_ctx"] == 8192
    assert body["temperature"] == 0.2

def test_generate_translates_think_option_to_chat_template_kwargs(
    mocker: MockerFixture,
) -> None:
    """generate con options think=False → think nativo + enable_thinking=False."""
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(200, {"choices": [{"message": {"content": "ok"}}]}),
    )
    _client().generate(model="qwen3:4b", prompt="x", options={"think": False})
    body = mock_request.call_args.kwargs["json"]
    assert body["think"] is False
    assert body["chat_template_kwargs"] == {"enable_thinking": False}

def test_generate_think_true_keeps_native_and_enables_thinking(
    mocker: MockerFixture,
) -> None:
    """generate con options think=True → enable_thinking=True para llama.cpp."""
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(200, {"choices": [{"message": {"content": "ok"}}]}),
    )
    _client().generate(model="qwen3:4b", prompt="x", options={"think": True})
    body = mock_request.call_args.kwargs["json"]
    assert body["think"] is True
    assert body["chat_template_kwargs"]["enable_thinking"] is True

def test_generate_raises_ollama_error_on_ollama_body_error(mocker: MockerFixture) -> None:
    """generate → OllamaError cuando Ollama responde {"error": ...} en el body."""
    _patch_transport(
        mocker,
        response=_FakeResponse(200, {"error": "model not found"}),
    )
    with pytest.raises(OllamaError):
        _client().generate(model="ghost", prompt="x")

def test_generate_raises_ollama_error_on_non_200_status(mocker: MockerFixture) -> None:
    """generate → OllamaError cuando el status HTTP no es 200."""
    _patch_transport(mocker, response=_FakeResponse(500, {}))
    with pytest.raises(OllamaError):
        _client().generate(model="llama3.2:3b", prompt="x")

def test_generate_raises_ollama_error_without_choices(mocker: MockerFixture) -> None:
    """generate → OllamaError cuando la respuesta no trae choices[0].message."""
    _patch_transport(mocker, response=_FakeResponse(200, {"id": "x"}))
    with pytest.raises(OllamaError):
        _client().generate(model="llama3.2:3b", prompt="x")

def test_generate_returns_empty_string_when_content_is_null(mocker: MockerFixture) -> None:
    """generate → "" cuando choices[0].message.content es null."""
    _patch_transport(
        mocker,
        response=_FakeResponse(200, {"choices": [{"message": {"content": None}}]}),
    )
    assert _client().generate(model="llama3.2:3b", prompt="x") == ""


def test_chat_forwards_options_when_provided(mocker: MockerFixture) -> None:
    """chat con options → num_predict se mapea a max_tokens (contrato OpenAI)."""
    messages = [{"role": "user", "content": "hola"}]
    mock_request = _patch_transport(
        mocker,
        response=_FakeResponse(
            200, {"choices": [{"message": {"role": "assistant", "content": "adiós"}}]}
        ),
    )
    _client().chat(
        model="llama3.2:3b", messages=messages,
        options={"num_predict": 128},
    )
    body = mock_request.call_args.kwargs["json"]
    assert body["max_tokens"] == 128
    assert "options" not in body
