"""Mixin de transporte y arranque del ``LlamaSwapManager``.

WHAT: request con retry/backoff, probes de readiness y ``ensure_running``.
WHY: separar el ciclo de vida de la fachada sin ciclos de imports.
WHERE: heredado por ``LlamaSwapManager`` en ``llama_swap_manager``.
"""

from __future__ import annotations

import logging
import random
import threading
import time
from pathlib import Path
from typing import Any, cast

import requests

from harness.model_router.backend_launcher import (
    BackendLaunchError,
    build_launch_command,
    spawn_detached,
)
from harness.model_router.llama_swap_config import (
    _BACKOFF_GROWTH,
    _READINESS_PROBES,
    HEALTH_TIMEOUT_S,
    MODELS_PATH,
    RUNNING_PATH,
    LlamaSwapConfig,
    LlamaSwapError,
    resolve_config,
)
from harness.model_router.request_governor import RequestGovernor

logger = logging.getLogger("harness.model_router.llama_swap_manager")


class _LlamaSwapTransportMixin:
    """HTTP con retry, readiness, lanzamiento y aseguramiento del backend."""

    #: Lock de clase: one backend -> un solo arranque concurrente (single-flight).
    _start_lock: threading.Lock = threading.Lock()

    def __init__(
        self, config: LlamaSwapConfig | None = None, governor: RequestGovernor | None = None
    ) -> None:
        """Guarda la config efectiva y el governor (sin I/O).

        Args:
            config: Configuracion del backend (None = resolver del entorno).
            governor: Governor anti-tormenta (None = uno nuevo; su semaforo
                sigue siendo el global del proceso: max-1 inferencia local).
        """
        self._config = config if config is not None else resolve_config()
        self._governor = governor if governor is not None else RequestGovernor()

    @property
    def base_url(self) -> str:
        """Base URL del proxy llama-swap."""
        return self._config.base_url

    @property
    def launcher(self) -> Path | None:
        """Ruta del launcher idempotente (None si no se configuro)."""
        return self._config.launcher

    @staticmethod
    def _dispatch(
        method: str, url: str, json_body: dict[str, Any] | None, timeout: float
    ) -> requests.Response:
        """Ejecuta GET o POST segun ``method`` (aislado para test/extender).

        Args:
            method: "GET" o "POST".
            url: URL completa del endpoint.
            json_body: Cuerpo JSON para POST (ignorado en GET).
            timeout: Timeout del intento en segundos.

        Returns:
            La ``requests.Response`` cruda.
        """
        if method.upper() == "GET":
            return requests.get(url, timeout=timeout)
        return requests.post(url, json=json_body, timeout=timeout)

    def _backoff_delay(self, attempt: int) -> float:
        """Delay de backoff exponencial con jitter uniforme ``(0, techo]``.

        Args:
            attempt: Indice del intento fallido (base 0).

        Returns:
            Segundos a dormir; 0.0 si ``retry_backoff_s`` es 0.
        """
        ceiling = self._config.retry_backoff_s * (_BACKOFF_GROWTH**attempt)
        if ceiling <= 0:
            return 0.0
        return random.uniform(0.0, ceiling)

    def _request_with_retry(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        timeout: float,
        attempts: int | None = None,
    ) -> requests.Response:
        """Request con reintentos y backoff exponencial + jitter.

        Args:
            method: "GET" o "POST".
            path: Ruta del endpoint (ej. "/v1/chat/completions").
            json_body: Cuerpo JSON para POST (None en GET).
            timeout: Timeout por intento en segundos.
            attempts: Intentos totales; None = ``config.retry_attempts``.

        Returns:
            La ``requests.Response`` con status 200.

        Raises:
            LlamaSwapError: Si se agotan los intentos (conexion o status != 200).
        """
        url = f"{self._config.base_url}{path}"
        total = attempts if attempts is not None else self._config.retry_attempts
        return self._retry_loop(method, url, json_body, timeout, total)

    def _retry_loop(
        self, method: str, url: str, json_body: dict[str, Any] | None,
        timeout: float, total: int,
    ) -> requests.Response:
        """Bucle de intentos con backoff y error final encadenado.

        Args:
            method: "GET" o "POST".
            url: URL completa del endpoint.
            json_body: Cuerpo JSON para POST.
            timeout: Timeout por intento en segundos.
            total: Intentos totales a realizar.
        Returns:
            La ``requests.Response`` con status 200.
        Raises:
            LlamaSwapError: Si se agotan los intentos.
        """
        last_error: LlamaSwapError | None = None
        for attempt in range(total):
            try:
                response = self._dispatch(method, url, json_body, timeout)
                if response.status_code == 200:
                    return response
                last_error = self._http_error(url, response.status_code)
            except requests.RequestException as exc:
                last_error = self._connection_error(url, exc)
            if attempt < total - 1:
                self._sleep_backoff(attempt, total, url)
        raise self._exhausted_error(url, total, last_error) from last_error

    @staticmethod
    def _http_error(url: str, status: int) -> LlamaSwapError:
        """Construye el error accionable de una respuesta con status != 200."""
        return LlamaSwapError(
            f"WHAT: HTTP {status} en {url}. "
            "WHY: el backend rechazo la peticion. "
            f"WHERE: LlamaSwapManager._request_with_retry ({url})"
        )

    @staticmethod
    def _connection_error(url: str, exc: Exception) -> LlamaSwapError:
        """Construye el error accionable de una falla de conexion."""
        return LlamaSwapError(
            f"WHAT: sin respuesta de {url} ({exc}). "
            "WHY: el backend no esta arriba o el puerto esta ocupado. "
            f"WHERE: LlamaSwapManager._request_with_retry ({url})"
        )

    @staticmethod
    def _exhausted_error(url: str, total: int, last_error: Exception | None) -> LlamaSwapError:
        """Construye el error final cuando se agotan los reintentos."""
        return LlamaSwapError(
            f"WHAT: agotados {total} intentos contra {url}. "
            f"WHY: ultimo fallo: {last_error}. "
            f"WHERE: LlamaSwapManager._request_with_retry ({url})"
        )

    def _sleep_backoff(self, attempt: int, total: int, url: str) -> None:
        """Duerme el backoff+jitter del intento fallido y registra el retry.

        Args:
            attempt: Indice del intento fallido (base 0).
            total: Intentos totales configurados.
            url: URL del endpoint (para el log accionable).
        """
        delay = self._backoff_delay(attempt)
        logger.debug(
            "llama_swap_manager: retry %s/%s en %.3fs (%s)", attempt + 1, total, delay, url
        )
        time.sleep(delay)

    def _get(self, path: str, timeout: float) -> dict[str, Any]:
        """GET JSON contra el backend, traduciendo fallos a LlamaSwapError.

        Args:
            path: Ruta del endpoint (ej. "/v1/models").
            timeout: Timeout en segundos.

        Returns:
            Dict JSON de la respuesta.

        Raises:
            LlamaSwapError: Si no hay conexion, timeout, status != 200 o
                JSON invalido.
        """
        url = f"{self._config.base_url}{path}"
        response = self._request_with_retry("GET", path, timeout=timeout, attempts=1)
        try:
            return cast(dict[str, Any], response.json())
        except ValueError as exc:
            raise LlamaSwapError(
                f"WHAT: respuesta no-JSON de {url} ({exc}). "
                "WHY: el endpoint no es OpenAI-compatible. "
                f"WHERE: LlamaSwapManager._get ({url})"
            ) from exc

    def _probe(self, path: str) -> bool:
        """Sondea best-effort un endpoint de diagnostico (nunca lanza).

        Args:
            path: Ruta a sondear (ej. "/health").

        Returns:
            True si responde 200 con JSON valido; False en cualquier fallo.
        """
        try:
            self._get(path, HEALTH_TIMEOUT_S)
        except LlamaSwapError as exc:
            logger.debug("llama_swap_manager: %s no disponible (%s)", path, exc)
            return False
        return True

    def is_up(self) -> bool:
        """True si ``GET /v1/models`` responde (backend vivo).

        Nunca lanza: es un chequeo de salud, no un contrato de inferencia.

        Returns:
            True si el backend responde 200; False en cualquier fallo.
        """
        try:
            self._get(MODELS_PATH, HEALTH_TIMEOUT_S)
        except LlamaSwapError as exc:
            logger.debug("llama_swap_manager: backend caido (%s)", exc)
            return False
        return True

    def is_ready(self) -> bool:
        """Readiness: liveness (``/v1/models``) + ``/health`` o ``/running``.

        Best-effort: el backend esta listo cuando cumple el contrato OpenAI y
        ademas expone algun endpoint de diagnostico. Si ninguno de los dos
        responde, se considera NO listo (vivo pero no verificable).

        Returns:
            True si el backend esta vivo y expone diagnostico; False si no.
        """
        if not self.is_up():
            return False
        if any(self._probe(path) for path in _READINESS_PROBES):
            return True
        logger.debug("llama_swap_manager: vivo pero sin /health ni /running")
        return False

    def list_models(self) -> list[str]:
        """Ids de modelos servidos (incluye aliases si el config los publica).

        Returns:
            Lista de ids (``data[].id``).

        Raises:
            LlamaSwapError: Si el backend no responde.
        """
        data = self._get(MODELS_PATH, HEALTH_TIMEOUT_S)
        return [str(item["id"]) for item in data.get("data", []) if item.get("id")]

    def loaded_models(self) -> list[str]:
        """Modelos cargados en VRAM (``GET /running``, best-effort).

        Returns:
            Nombres de modelos residentes; [] si el endpoint falla.
        """
        try:
            data = self._get(RUNNING_PATH, HEALTH_TIMEOUT_S)
        except LlamaSwapError as exc:
            logger.debug("llama_swap_manager: /running no disponible (%s)", exc)
            return []
        running = data.get("running", [])
        if not isinstance(running, list):
            return []
        return [
            str(item.get("model") if isinstance(item, dict) else item)
            for item in running
            if item
        ]

    def _launch_command(self) -> list[str]:
        """Comando de arranque delegado a ``backend_launcher`` (SSOT).

        Prefiere el binario directo (SILENCIOSO); si no existe, cae al launcher.

        Returns:
            Lista de argumentos para ``subprocess.Popen``.

        Raises:
            LlamaSwapError: Si ni el binario ni el launcher existen.
        """
        try:
            return build_launch_command(self._config)
        except BackendLaunchError as exc:
            raise LlamaSwapError(str(exc)) from exc

    def _spawn(self) -> None:
        """Lanza el backend desacoplado delegando en ``backend_launcher``.

        El proceso no hereda ni abre consola/ventana (multiplataforma), asi que
        el arranque bajo demanda es SILENCIOSO.

        Raises:
            LlamaSwapError: Si no hay binario/launcher o no se puede ejecutar.
        """
        command = self._launch_command()
        try:
            spawn_detached(command, cwd=str(Path(command[0]).parent))
        except BackendLaunchError as exc:
            raise LlamaSwapError(str(exc)) from exc

    def _wait_until_up(self, timeout_s: float) -> bool:
        """Sondea el health hasta que el backend responde o vence el margen.

        Args:
            timeout_s: Margen maximo de espera en segundos.

        Returns:
            True si el backend quedo arriba dentro del margen.
        """
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if self.is_up():
                return True
            time.sleep(self._config.poll_interval_s)
        return False

    def ensure_running(self) -> bool:
        """Garantiza el backend arriba: no-op si responde, si no lo lanza.

        Single-flight: el lock de clase serializa los llamadores, de modo que
        dos hilos concurrentes no lanzan dos ``llama-swap`` (race TOCTOU). El
        segundo espera al primero y, al verlo arriba, no arranca nada.

        Returns:
            True si el backend quedo disponible; False si no arranco a tiempo.
        """
        with self._start_lock:
            if self.is_up():
                logger.debug(
                    "llama_swap_manager: backend ya arriba en %s", self._config.base_url
                )
                return True
            return self._launch_and_wait()

    def _launch_and_wait(self) -> bool:
        """Lanza el backend y espera a que responda (single-flight ya tomado).

        Returns:
            True si el backend quedo arriba; False si fallo el lanzamiento o
            no respondio a tiempo.
        """
        try:
            logger.info(
                "llama_swap_manager: backend caido, lanzando %s", self._config.launcher
            )
            self._spawn()
        except LlamaSwapError as exc:
            logger.warning("llama_swap_manager: no se pudo lanzar el backend (%s)", exc)
            return False
        if self._wait_until_up(self._config.start_timeout_s):
            logger.info("llama_swap_manager: backend arriba en %s", self._config.base_url)
            return True
        logger.warning(
            "llama_swap_manager: backend no respondio tras %ss",
            self._config.start_timeout_s,
        )
        return False
