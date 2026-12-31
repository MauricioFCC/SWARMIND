"""Mixin de inferencia y ciclo de vida del ``OllamaClient``.

WHAT: ``generate``, ``chat``, ``embed``, ``warm``, ``unload``, ``pull`` y capacidades.
WHY: separar inferencia de transporte sin cambiar el contrato publico.
WHERE: heredado por ``OllamaClient`` en ``ollama_client``.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from harness.model_router.ollama_client_protocol import (
    BACKEND_NAME,
    CHAT_COMPLETIONS_PATH,
    DEFAULT_KEEP_ALIVE,
    EMBEDDING_ENCODING_FORMAT,
    EMBEDDINGS_PATH,
    GENERATE_PATH,
    MODELS_UNLOAD_PATH,
    UNLOAD_KEEP_ALIVE,
    WARM_MAX_TOKENS,
    WARM_PROMPT,
    OllamaError,
    _apply_options,
    _build_error,
    _extract_message_content,
)

logger = logging.getLogger("harness.model_router.ollama_client")


class _OllamaClientInferenceMixin:
    """Inferencia, embeddings y ciclo de vida en RAM del cliente local."""

    _last_reasoning_content: str | None

    if TYPE_CHECKING:
        def _request(
            self,
            method: str,
            path: str,
            body: dict[str, Any] | None = None,
            timeout: float | None = None,
        ) -> dict[str, Any]: ...

    def generate(
        self, model: str, prompt: str, keep_alive: str = DEFAULT_KEEP_ALIVE,
        images: list[str] | None = None, options: dict[str, Any] | None = None,
    ) -> str:
        """Genera texto (POST /v1/chat/completions, sin stream).

        OpenAI no tiene un endpoint /completions fiable en todos los backends, asi que un
        prompt unico viaja como un mensaje de chat ``{"role": "user", "content": prompt}``.

        Args:
            model: Id del modelo (ej. "llama3.2:3b").
            prompt: Texto de entrada para el modelo.
            keep_alive: Residencia en RAM; viaja como campo extra (Ollama lo
                respeta; llama-server/llama-swap lo ignoran).
            images: Imagenes base64 opcionales para modelos vision; viajan como campo extra "images" del body.
            options: Opciones tipo Ollama por llamada (num_ctx, num_gpu,
                keep_alive, temperature, num_predict, think...). Se fusionan en
                el body: ``num_predict`` -> ``max_tokens``; ``think`` ->
                ``chat_template_kwargs.enable_thinking`` (conservando ``think``
                nativo); el resto como campos extra. None = defaults del modelo.

        Returns:
            Texto generado (``choices[0].message.content``); si viene vacio,
            el ``reasoning_content`` limpio de envoltorios. El crudo queda en
            ``last_reasoning_content``.

        Raises:
            OllamaError: Si la llamada falla o la respuesta no trae contenido.
        """
        return self._generate_impl(model, prompt, keep_alive, images, options)

    def _generate_impl(
        self, model: str, prompt: str, keep_alive: str,
        images: list[str] | None, options: dict[str, Any] | None,
    ) -> str:
        """Implementa ``generate``: arma el body, invoca y extrae el texto.

        Args:
            model: Id del modelo.
            prompt: Texto de entrada.
            keep_alive: Residencia en RAM.
            images: Imagenes base64 opcionales.
            options: Opciones tipo Ollama por llamada.

        Returns:
            Texto generado por el modelo.

        Raises:
            OllamaError: Si la llamada falla o la respuesta no trae contenido.
        """
        body: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "keep_alive": keep_alive,
        }
        if images:
            body["images"] = list(images)
        _apply_options(body, options)
        return self._chat_request(body, model, "generate")

    def _chat_request(
        self, body: dict[str, Any], model: str, label: str
    ) -> str:
        """Envía un body de chat, valida el error y extrae el texto.

        Args:
            body: Body JSON de la petición de chat.
            model: Id del modelo (contexto de error).
            label: Nombre del método llamador para el mensaje de error.

        Returns:
            Texto del asistente.

        Raises:
            OllamaError: Si el backend reporta error o no trae contenido.
        """
        data = self._request("POST", CHAT_COMPLETIONS_PATH, body=body)
        error = data.get("error")
        if error:
            raise _build_error(
                f"Backend reporto error en {label}", str(error),
                f"POST {CHAT_COMPLETIONS_PATH} (model={model})",
            )
        message = _extract_message_content(data, CHAT_COMPLETIONS_PATH, model)
        self._last_reasoning_content = message.reasoning_content
        return message.text

    def chat(
        self, model: str, messages: list[dict[str, Any]], keep_alive: str = DEFAULT_KEEP_ALIVE,
        options: dict[str, Any] | None = None,
    ) -> str:
        """Mantiene una conversacion (POST /v1/chat/completions).

        Args:
            model: Id del modelo.
            messages: Mensajes con formato OpenAI/Ollama
                (ej. [{"role": "user", "content": "hola"}]).
            keep_alive: Residencia en RAM (campo extra).
            options: Opciones por llamada; temperature/max_tokens/seed se
                envian como campos estandar, ``think`` se traduce a
                ``chat_template_kwargs.enable_thinking`` y el resto como
                extra (ver generate()).

        Returns:
            Texto del asistente (``choices[0].message.content``); si viene
            vacio, el ``reasoning_content`` limpio de envoltorios. El crudo
            queda en ``last_reasoning_content``.

        Raises:
            OllamaError: Si la llamada falla o la respuesta no trae contenido.
        """
        body: dict[str, Any] = {
            "model": model, "messages": messages, "stream": False,
            "keep_alive": keep_alive,
        }
        _apply_options(body, options)
        return self._chat_request(body, model, "chat")

    def embed(self, model: str, input_text: str | list[str]) -> list[list[float]]:
        """Genera embeddings del texto con el modelo local (POST /v1/embeddings).

        Migrado de la API nativa de Ollama (`/api/embed`) a la API
        OpenAI-compatible: `input` puede ser texto unico o lista, y la respuesta
        llega en `data[].embedding` indexada por `index`.

        Args:
            model: Nombre del modelo con capacidad de embedding.
            input_text: Texto unico o lista de textos a vectorizar.

        Returns:
            Lista de vectores de embedding, uno por texto de entrada (mismo orden).

        Raises:
            OllamaError: Si la llamada falla o el modelo no soporta embeddings.
        """
        body: dict[str, Any] = {
            "model": model,
            "input": input_text,
            "encoding_format": EMBEDDING_ENCODING_FORMAT,
        }
        data = self._request("POST", EMBEDDINGS_PATH, body=body)
        items = data.get("data", [])
        if not isinstance(items, list):
            return []
        # Orden estable por `index`: la API OpenAI no garantiza el orden de llegada.
        ordered = sorted(items, key=lambda item: item.get("index", 0))
        return [[float(value) for value in item.get("embedding", [])] for item in ordered]

    # ------------------------------------------------------------------
    # Ciclo de vida en RAM
    # ------------------------------------------------------------------
    def warm(self, model: str, keep_alive: str = DEFAULT_KEEP_ALIVE) -> bool:
        """Precarga el modelo en RAM via POST /v1/chat/completions.

        llama-swap y llama-server no exponen ``/api/generate``, asi que el
        warm usa el endpoint OpenAI con ``max_tokens=1`` y ``stream=False``:
        un token basta para forzar la carga del modelo. ``keep_alive`` viaja
        como campo extra (Ollama lo respeta; llama-swap lo ignora).

        Args:
            model: Nombre del modelo a precargar.
            keep_alive: Tiempo que el modelo permanece en RAM ("5m").

        Returns:
            True si el backend acepto la peticion (HTTP 200), es decir el
            modelo quedo cargado.

        Raises:
            OllamaError: Si la llamada falla (backend caido, modelo
                inexistente o status HTTP distinto de 200).
        """
        body: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": WARM_PROMPT}],
            "max_tokens": WARM_MAX_TOKENS,
            "stream": False,
            "keep_alive": keep_alive,
        }
        self._request("POST", CHAT_COMPLETIONS_PATH, body=body)
        return True

    def unload(self, model: str) -> bool:
        """Descarga el modelo de RAM (llama-swap con fallback a Ollama nativo).

        Intenta primero ``POST /api/models/unload/<model>`` (llama-swap),
        que no existe en Ollama nativo; si falla, cae al mecanismo nativo
        ``POST /api/generate`` con ``keep_alive=0``. Asi funciona con
        llama-swap, Ollama y llama-server.

        Args:
            model: Nombre del modelo a descargar.

        Returns:
            True si alguno de los dos backends acepto la descarga.

        Raises:
            OllamaError: Si ni llama-swap ni la API nativa pudieron
                descargar el modelo.
        """
        try:
            self._request("POST", f"{MODELS_UNLOAD_PATH}/{model}")
            return True
        except OllamaError as exc:
            logger.debug(
                "unload: %s no disponible (%s); fallback a %s",
                MODELS_UNLOAD_PATH,
                exc,
                GENERATE_PATH,
            )
        self._unload_native(model)
        return True

    def _unload_native(self, model: str) -> None:
        """Fallback: descarga via /api/generate con keep_alive=0 (Ollama).

        Args:
            model: Nombre del modelo a descargar.

        Raises:
            OllamaError: Si el backend nativo tampoco responde o falla.
        """
        self._request(
            "POST",
            GENERATE_PATH,
            body={"model": model, "prompt": "", "keep_alive": UNLOAD_KEEP_ALIVE, "stream": False},
        )

    # ------------------------------------------------------------------
    # Instalacion y capacidades
    # ------------------------------------------------------------------
    def pull(self, model: str) -> bool:
        """Instala el modelo en Ollama si no esta descargado (POST /api/pull).

        Args:
            model: Nombre del modelo a instalar (ej. "llama3.2:3b").

        Returns:
            True si el modelo quedo disponible (status "success" o exito).

        Raises:
            OllamaError: Si la descarga falla, el modelo no existe o la
                API devuelve status != 200 (incluye 404).
        """
        data = self._request("POST", "/api/pull", body={"model": model, "stream": False})
        error = data.get("error")
        if error:
            raise _build_error("Ollama reporto error en pull", str(error), f"POST /api/pull (model={model})")
        return data.get("status") == "success" or bool(data)

    def capabilities(self, model: str) -> dict[str, Any]:
        """Devuelve metadatos deterministas del modelo (sin endpoint).

        La API OpenAI-compatible no expone un endpoint tipo ``/api/show``,
        por lo que no hay lista real de capacidades. Se devuelve un dict
        minimo y estable para no romper a los llamadores que solo necesitan
        identificar el backend.

        Args:
            model: Id del modelo a inspeccionar.

        Returns:
            Dict con "model" y "backend" ("openai-compatible").
        """
        return {"model": model, "backend": BACKEND_NAME}

    def has_capability(self, model: str, capability: str) -> bool:
        """Comprueba si el modelo expone una clave de capability conocida.

        En OpenAI-compatible no se pueden enumerar capacidades reales; el
        unico dato disponible son las claves de ``capabilities()``.

        Args:
            model: Id del modelo.
            capability: Clave a verificar (ej. "backend").

        Returns:
            True si la clave esta presente en ``capabilities(model)``.
        """
        return capability in self.capabilities(model)
