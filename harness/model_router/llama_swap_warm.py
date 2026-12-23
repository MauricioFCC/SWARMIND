"""Mixin de precarga, swap y descarga del ``LlamaSwapManager``.

WHAT: ``warm``, ``verify_swap``, ``ensure_model`` y ``unload_all``.
WHY: separar la gestion de VRAM de la fachada sin ciclos de imports.
WHERE: heredado por ``LlamaSwapManager`` en ``llama_swap_manager``.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import requests

from harness.model_router.llama_swap_config import (
    CHAT_COMPLETIONS_PATH,
    UNLOAD_PATH,
    WARM_MAX_TOKENS,
    LlamaSwapError,
)

logger = logging.getLogger("harness.model_router.llama_swap_manager")


def _require_warm_model(model: str) -> None:
    """Valida que el id del modelo a precargar no esté vacío.

    Args:
        model: Id del modelo.

    Raises:
        LlamaSwapError: Si ``model`` es vacío o solo espacios.
    """
    if not model.strip():
        raise LlamaSwapError(
            "WHAT: model vacio. "
            "WHY: sin id no hay modelo que precargar. "
            "WHERE: LlamaSwapManager.warm"
        )


class _LlamaSwapWarmMixin:
    """Precalentamiento, verificacion de swap y liberacion de VRAM."""

    _config: Any
    _governor: Any

    if TYPE_CHECKING:
        def _request_with_retry(
            self,
            method: str,
            path: str,
            *,
            json_body: dict[str, Any] | None = None,
            timeout: float,
            attempts: int | None = None,
        ) -> requests.Response: ...

        def loaded_models(self) -> list[str]: ...

        def ensure_running(self) -> bool: ...

    def warm(
        self, model: str, *, prompt_tokens: int | None = None, model_ctx: int | None = None,
        free_vram_mb: int | None = None, footprint_mb: int | None = None, unloadable_mb: int = 0,
    ) -> bool:
        """Precalienta un modelo forzando su carga (POST chat, 1 token).

        llama-swap carga el modelo al recibir una peticion proxied; el
        ``/v1/models`` no lo carga. Un chat minimo lo sube a VRAM y verifica
        que el swap (descarga del anterior) funciona. Reintenta con backoff.

        Anti-tormenta: si el circuito del modelo esta abierto o el governor
        rechaza el presupuesto (prompt > ventana o VRAM sin margen), retorna
        False SIN tocar el backend (el llamador NO debe reintentar lo mismo).

        Args:
            model: Id del modelo (canonico o alias) a precargar.
            prompt_tokens: Tokens estimados del prompt (None = sin gate ctx).
            model_ctx: Ventana del modelo en tokens (None = sin gate ctx).
            free_vram_mb: VRAM libre en MB (None = desconocida -> se permite).
            footprint_mb: VRAM estimada del modelo en MB (None = sin gate).
            unloadable_mb: VRAM liberable descargando residentes.

        Returns:
            True si el backend acepto la peticion; False si fallo o el
            governor la rechazo fail-fast.

        Raises:
            LlamaSwapError: Si ``model`` esta vacio.
        """
        return self._warm_impl(model, prompt_tokens, model_ctx, free_vram_mb, footprint_mb, unloadable_mb)

    def _warm_impl(
        self, model: str, prompt_tokens: int | None, model_ctx: int | None,
        free_vram_mb: int | None, footprint_mb: int | None, unloadable_mb: int,
    ) -> bool:
        """Implementación de ``warm`` tras validar los parámetros.

        Args:
            model: Id del modelo a precargar.
            prompt_tokens: Tokens estimados del prompt o None.
            model_ctx: Ventana del modelo en tokens o None.
            free_vram_mb: VRAM libre en MB o None.
            footprint_mb: VRAM estimada del modelo o None.
            unloadable_mb: VRAM liberable descargando residentes.
        Returns:
            True si el backend acepto la peticion; False si se rechazo.
        Raises:
            LlamaSwapError: Si ``model`` esta vacio.
        """
        _require_warm_model(model)
        if not self._governor.allow(model):
            logger.warning(
                "llama_swap_manager: warm %s omitido (circuito abierto, sin reintento)", model
            )
            return False
        if not self._admit_or_reject(
            model, prompt_tokens, model_ctx, free_vram_mb, footprint_mb, unloadable_mb
        ):
            return False
        return self._run_warm_slot(model)

    def _run_warm_slot(self, model: str) -> bool:
        """Toma el slot de inferencia y ejecuta el warm del backend.

        Args:
            model: Id del modelo a precargar.

        Returns:
            True si el backend acepto la peticion; False si no habia slot.
        """
        with self._governor.slot() as held:
            if not held:
                logger.warning(
                    "llama_swap_manager: warm %s sin slot (otra inferencia en curso)", model
                )
                return False
            return self._warm_request(model)

    def _admit_or_reject(
        self, model: str, prompt_tokens: int | None, model_ctx: int | None,
        free_vram_mb: int | None, footprint_mb: int | None, unloadable_mb: int,
    ) -> bool:
        """Gate fail-fast del governor: True = proceder al backend.

        Solo se evalua si el llamador aporta el presupuesto completo
        (prompt+ctx+footprint); si no, se permite (compat con el warm
        historico). El rechazo NO cuenta como fallo del breaker (no hubo
        intento real contra el backend).

        Args:
            model: Id del modelo (solo para el log accionable).
            prompt_tokens: Tokens estimados (None = sin gate).
            model_ctx: Ventana del modelo (None = sin gate).
            free_vram_mb: VRAM libre (None = desconocida -> se permite).
            footprint_mb: VRAM estimada del modelo (None = sin gate).
            unloadable_mb: VRAM liberable descargando residentes.

        Returns:
            True si puede intentar; False si fue rechazado (ya logueado).
        """
        if prompt_tokens is None or model_ctx is None or footprint_mb is None:
            return True
        return self._admit_gate(
            model, prompt_tokens, model_ctx, free_vram_mb, footprint_mb, unloadable_mb
        )

    def _admit_gate(
        self, model: str, prompt_tokens: int, model_ctx: int,
        free_vram_mb: int | None, footprint_mb: int, unloadable_mb: int,
    ) -> bool:
        """Consulta al governor y registra el rechazo si lo hay.

        Args:
            model: Id del modelo para el log.
            prompt_tokens: Tokens estimados del prompt.
            model_ctx: Ventana del modelo en tokens.
            free_vram_mb: VRAM libre en MB o None.
            footprint_mb: VRAM estimada del modelo.
            unloadable_mb: VRAM liberable descargando residentes.

        Returns:
            True si el governor admite; False si rechaza.
        """
        admitted, reason = self._governor.admit(
            prompt_tokens, model_ctx, free_vram_mb, footprint_mb, unloadable_mb=unloadable_mb
        )
        if admitted:
            return True
        logger.warning("llama_swap_manager: warm %s rechazado por governor (%s)", model, reason)
        return False

    def _warm_request(self, model: str) -> bool:
        """POST de warm contra el backend con registro en el breaker.

        Args:
            model: Id del modelo a precargar (slot del governor ya tomado).

        Returns:
            True si el backend acepto (registra exito); False si fallo
            (registra fallo para el circuit breaker).
        """
        body = {
            "model": model,
            "messages": [{"role": "user", "content": "."}],
            "max_tokens": WARM_MAX_TOKENS,
            "stream": False,
        }
        try:
            self._request_with_retry(
                "POST",
                CHAT_COMPLETIONS_PATH,
                json_body=body,
                timeout=self._config.start_timeout_s,
            )
        except LlamaSwapError as exc:
            self._governor.record_failure(model)
            logger.warning("llama_swap_manager: warm %s fallo (%s)", model, exc)
            return False
        self._governor.record_success(model)
        logger.info("llama_swap_manager: modelo %s precargado", model)
        return True

    def verify_swap(self, model: str) -> bool:
        """Verifica best-effort que ``model`` quedo residente tras el warm.

        Si ``/running`` no esta o falla, NO se bloquea: se asume exito porque
        el warm ya confirmo que el backend sirvio la peticion.

        Args:
            model: Id del modelo que deberia estar cargado.

        Returns:
            True si el modelo figura en ``/running`` o el endpoint no esta;
            False solo si ``/running`` responde y el modelo no aparece.
        """
        loaded = self.loaded_models()
        if not loaded:
            logger.debug("llama_swap_manager: /running vacio o ausente; verify best-effort")
            return True
        if model in loaded:
            logger.info("llama_swap_manager: swap verificado, %s residente", model)
            return True
        logger.warning(
            "llama_swap_manager: WHAT: %s no figura en /running %s. "
            "WHY: el swap pudo no completar. "
            "WHERE: LlamaSwapManager.verify_swap",
            model,
            loaded,
        )
        return False

    def ensure_model(self, model: str, warm: bool = True) -> bool:
        """Garantiza backend arriba y (si ``warm``) el modelo pedido residente.

        Suicheo robusto: si ``model`` ya esta cargado no se recarga; si hay
        otro modelo residente se descarga (best-effort) antes de precargar,
        para evitar la colision de VRAM en 8GB. ``verify_swap`` es best-effort
        y nunca bloquea el exito del warm.

        Args:
            model: Id del modelo a servir (canonico o alias).
            warm: True = fuerza carga/swap; False = solo garantiza el backend.

        Returns:
            True si el backend esta arriba y (si ``warm``) el modelo cargo.
        """
        if not self.ensure_running():
            return False
        if not warm:
            return True
        loaded = self.loaded_models()
        if model in loaded:
            logger.info("llama_swap_manager: %s ya cargado; sin recarga", model)
            return True
        if loaded:
            logger.info("llama_swap_manager: descargando residentes %s antes de %s", loaded, model)
            self.unload_all()
        if not self.warm(model):
            return False
        self.verify_swap(model)
        return True

    def unload_all(self) -> bool:
        """Descarga todos los modelos residentes (libera VRAM).

        Returns:
            True si el backend acepto la orden; False si fallo o no la expone.
        """
        url = f"{self._config.base_url}{UNLOAD_PATH}"
        # Timeout largo: descargar un 9B de VRAM tarda mas que un health check.
        try:
            response = requests.post(url, timeout=self._config.start_timeout_s)
        except requests.RequestException as exc:
            logger.warning("llama_swap_manager: unload_all fallo (%s)", exc)
            return False
        if response.status_code != 200:
            logger.warning("llama_swap_manager: unload_all -> HTTP %s", response.status_code)
            return False
        logger.info("llama_swap_manager: VRAM liberada (unload all)")
        return True
