"""Mixin de transporte HTTP y consultas del ``OllamaClient``.

WHAT: cache de tags, ``_request`` centralizado, disponibilidad y listados.
WHY: separar la capa de red de la fachada sin cambiar el contrato publico.
WHERE: heredado por ``OllamaClient`` en ``ollama_client``.
"""

from __future__ import annotations

import logging
import time
from typing import Any, cast

import requests

from harness.model_router.ollama_client_protocol import (
    AVAILABILITY_TIMEOUT,
    MODELS_PATH,
    RUNNING_PATH,
    OllamaError,
    _build_error,
    _parse_running_models,
)

logger = logging.getLogger("harness.model_router.ollama_client")


class _OllamaClientTransportMixin:
    """Transporte HTTP, cache de modelos y disponibilidad del cliente local."""

    _base_url: str
    _timeout: float
    _tags_cache: tuple[float, list[str]] | None

    def _cached_tags(self, ttl_s: float = 60.0) -> list[str] | None:
        """Modelos cacheados si estan frescos (evita HTTP por routing).

        Args:
            ttl_s: Segundos de validez de la cache.

        Returns:
            Lista cacheada o None si expiro/ausente.
        """

        if self._tags_cache is None:
            return None
        stamped, models = self._tags_cache
        if time.monotonic() - stamped > ttl_s:
            return None
        return models

    def _store_tags(self, models: list[str]) -> None:
        """Guarda modelos en cache con timestamp.

        Args:
            models: Nombres de modelos instalados.
        """

        self._tags_cache = (time.monotonic(), list(models))

    # ------------------------------------------------------------------
    # Helper privado centralizado
    # ------------------------------------------------------------------
    def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Ejecuta una peticion HTTP contra el backend y traduce fallos a OllamaError.

        Args:
            method: Verbo HTTP ("GET" o "POST").
            path: Ruta del endpoint (ej. "/v1/models").
            body: Payload JSON opcional para la peticion.
            timeout: Timeout en segundos; si es None usa el del cliente.

        Returns:
            Dict JSON parseado de la respuesta de Ollama.

        Raises:
            OllamaError: Si hay error de conexion, timeout, cualquier otra
                ``requests.RequestException`` (InvalidURL, SSLError,
                TooManyRedirects, ChunkedEncodingError...), status HTTP
                distinto de 200 o respuesta JSON invalida.
        """
        url = f"{self._base_url}{path}"
        effective_timeout = self._timeout if timeout is None else timeout
        response = self._http_request(method, url, body, effective_timeout)
        if response.status_code != 200:
            error_text = self._extract_error(response)
            raise _build_error(f"HTTP {response.status_code}", error_text, f"{method} {url}")
        return self._parse_json(response, method, url)

    def _http_request(
        self, method: str, url: str, body: dict[str, Any] | None, timeout: float
    ) -> requests.Response:
        """Ejecuta requests.request traduciendo fallos de red a OllamaError.

        Args:
            method: Verbo HTTP.
            url: URL completa.
            body: Payload JSON opcional.
            timeout: Timeout efectivo en segundos.

        Returns:
            La ``requests.Response`` cruda.

        Raises:
            OllamaError: Si ocurre un fallo de conexión, timeout u otro.
        """
        try:
            return requests.request(method, url, json=body, timeout=timeout)
        except requests.ConnectionError as exc:
            raise _build_error("ConnectionError al conectar con Ollama", str(exc), f"{method} {url}") from exc
        except requests.Timeout as exc:
            raise _build_error(f"Timeout tras {timeout}s", str(exc), f"{method} {url}") from exc
        except requests.RequestException as exc:
            raise _build_error(
                f"{type(exc).__name__} al comunicarse con el backend",
                str(exc) or "fallo de red no clasificado",
                f"{method} {url}",
            ) from exc

    @staticmethod
    def _parse_json(
        response: requests.Response, method: str, url: str
    ) -> dict[str, Any]:
        """Parsea el JSON de la respuesta o lanza OllamaError si es invalido.

        Args:
            response: Respuesta HTTP.
            method: Verbo HTTP.
            url: URL completa.

        Returns:
            Dict JSON parseado.

        Raises:
            OllamaError: Si el body no es JSON valido.
        """
        try:
            return cast(dict[str, Any], response.json())
        except ValueError as exc:
            raise _build_error("Respuesta JSON invalida", str(exc), f"{method} {url}") from exc

    @staticmethod
    def _extract_error(response: requests.Response) -> str:
        """Extrae el mensaje de error del body de una respuesta fallida de Ollama.

        Args:
            response: Respuesta HTTP de requests con status != 200.

        Returns:
            Mensaje de error de Ollama si el body es JSON con clave "error",
            el texto crudo del body, o un fallback con el status HTTP.
        """
        try:
            error = response.json().get("error")
        except ValueError:
            error = None
        if error:
            return str(error)
        return response.text.strip() or f"HTTP {response.status_code}"

    # ------------------------------------------------------------------
    # Disponibilidad y listado
    # ------------------------------------------------------------------
    def is_available(self) -> bool:
        """Comprueba si la API responde con un timeout corto de 2s.

        Habla la API OpenAI-compatible (GET /v1/models); usa la cache de
        tags si esta fresca (evita 1 HTTP por routing).

        Returns:
            True si GET /v1/models respondio correctamente, False si hubo
            cualquier error (incluye el backend apagado).
        """
        if self._cached_tags() is not None:
            return True
        try:
            self._request("GET", MODELS_PATH, timeout=AVAILABILITY_TIMEOUT)
        except OllamaError as exc:
            logger.debug("Backend no disponible (WHAT: health check fallido; WHERE: is_available; WHY: %s)", exc)
            return False
        return True

    def list_models(self) -> list[str]:
        """Devuelve los ids de los modelos instalados (GET /v1/models).

        Returns:
            Lista con los ids de los modelos (``data[].id``).

        Raises:
            OllamaError: Si el backend no responde o devuelve status != 200.
        """
        data = self._request("GET", MODELS_PATH)
        models = [model["id"] for model in data.get("data", []) if model.get("id")]
        self._store_tags(models)
        return models

    def loaded_models(self) -> list[str]:
        """Devuelve los modelos cargados en RAM (best-effort, nunca lanza).

        Usa ``GET /running`` de llama-swap, que no forma parte del estandar
        OpenAI. Si el backend no lo expone (Ollama nativo, llama-server) o
        falla, devuelve [] sin lanzar: es informacion de diagnostico, no un
        contrato de inferencia.

        Returns:
            Lista de modelos cargados; [] si el endpoint no existe o falla.
        """
        try:
            data = self._request("GET", RUNNING_PATH, timeout=AVAILABILITY_TIMEOUT)
        except OllamaError as exc:
            logger.debug("loaded_models: /running no disponible (%s); se asume []", exc)
            return []
        return _parse_running_models(data)
