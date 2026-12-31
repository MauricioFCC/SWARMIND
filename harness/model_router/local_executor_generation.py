"""Mixin de generacion local y validacion final del ``LocalExecutor``.

WHAT: degradacion anti-TDR, guard de ventana, generacion y salida degenerada.
WHY: separar la generacion de la fachada sin ciclos de imports.
WHERE: heredado por ``LocalExecutor`` en ``local_executor``.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from harness.model_router.fleet_manifest import FLEET
from harness.model_router.gpu_guard import pick_safe_model, safe_num_ctx, should_degrade
from harness.model_router.local_executor_rules import (
    _LOCAL_TEXT_TIERS,
    CLOSED_TASK_NUM_PREDICT,
    CLOSED_TASK_PREFIX,
    CLOSED_TASK_THINK,
    LocalExecutionResult,
    _is_degenerate_output,
    _tier_keep_alive,
)
from harness.model_router.model_windows import fits_in_window

logger = logging.getLogger("harness.model_router.local_executor")


class _LocalExecutorGenerationMixin:
    """Generacion local con degradacion de VRAM y validacion de salida."""

    _governor: Any
    _tiers: Any
    _client: Any

    if TYPE_CHECKING:
        def _to_cloud(self, reason: str) -> LocalExecutionResult: ...

        def _count_local(self) -> None: ...

    def _maybe_degrade(self, model: str, free: int | None) -> str:
        """Degrada al texto mas chico que quepa si falta VRAM (anti-TDR).

        Args:
            model: Modelo pedido por el router.
            free: VRAM libre en MB (None = sin dato).

        Returns:
            Modelo seguro (el pedido si ya cabe).
        """
        if not should_degrade(model, free):
            return model
        candidates = [entry.id for entry in FLEET if entry.tier in _LOCAL_TEXT_TIERS]
        safe_model = pick_safe_model(model, candidates, free)
        if safe_model != model:
            logger.warning(
                "local_executor: %s no cabe con %s MB libres (anti-TDR); "
                "degrado a %s", model, free, safe_model,
            )
        return safe_model

    def _window_guard(self, model: str, task: str) -> LocalExecutionResult | None:
        """Deriva a cloud si el prompt excede la ventana (anti-loop/OOM).

        Args:
            model: Modelo elegido.
            task: Tarea original.

        Returns:
            Resultado cloud si no cabe; None si cabe y sigue el flujo.
        """
        if fits_in_window(model, task_chars=len(task)):
            return None
        return self._to_cloud(
            f"prompt excede la ventana de {model} (anti-loop "
            "compactacion/OOM): fallback a cloud"
        )

    def _generate_locally(
        self, task: str, model: str, free: int | None, tier: object,
    ) -> LocalExecutionResult:
        """Genera en el modelo local y valida la salida (verificacion final).

        El slot del governor lo toma el llamador (``execute``/``execute_batch``);
        aqui solo se consulta el breaker: un modelo con 3 fallos consecutivos
        deriva a cloud SIN tocar el backend (anti-tormenta de reintentos).

        Args:
            task: Tarea cerrada.
            model: Modelo local elegido.
            free: VRAM libre en MB (None = sin dato).
            tier: Tier decidido (para el keep_alive).

        Returns:
            Resultado local si la salida es sana; cloud si falla o degenera.
        """
        if not self._governor.allow(model):
            return self._to_cloud(
                f"circuito abierto para {model} (fallos consecutivos): fallback a cloud"
            )
        keep_alive = _tier_keep_alive(self._tiers, tier)
        data, error = self._request_generation(model, task, free, keep_alive)
        if error is not None:
            return self._to_cloud(
                f"fallo del modelo local ({error}): fallback a cloud"
            )
        return self._validate_output(model, data)

    def _request_generation(
        self, model: str, task: str, free: int | None, keep_alive: object
    ) -> tuple[object, Exception | None]:
        """Ejecuta la generación local y captura fallos del backend.

        Args:
            model: Modelo local elegido.
            task: Tarea cerrada.
            free: VRAM libre en MB (None = sin dato).
            keep_alive: Política de keep_alive del tier.

        Returns:
            Tupla (datos, None) si generó o (None, excepción) si falló.
        """
        try:
            data = self._client.generate(
                model, CLOSED_TASK_PREFIX + task, keep_alive=keep_alive,
                options={
                    "num_predict": CLOSED_TASK_NUM_PREDICT,
                    "think": CLOSED_TASK_THINK,
                    "num_ctx": safe_num_ctx(model, free),
                },
            )
        except Exception as exc:  # noqa: BLE001 - fallback a cloud, no crash
            self._governor.record_failure(model)
            logger.warning("local_executor: fallo local (%s), fallback a cloud", exc)
            return None, exc
        return data, None

    def _validate_output(self, model: str, data: object) -> LocalExecutionResult:
        """Valida la salida (verificacion final) y registra el breaker.

        Args:
            model: Modelo local que genero.
            data: Respuesta cruda del cliente (dict con "response" o str).

        Returns:
            Resultado local si la salida es sana; cloud si degenera.
        """
        output = str(data.get("response", "")) if isinstance(data, dict) else str(data)
        if _is_degenerate_output(output):
            self._governor.record_failure(model)
            logger.warning(
                "local_executor: %s devolvio salida degenerada "
                "(verificacion final), fallback a cloud", model,
            )
            return self._to_cloud(
                f"salida degenerada de {model} (verificacion final): "
                "fallback a cloud"
            )
        self._governor.record_success(model)
        self._count_local()
        logger.info("local_executor: tarea cerrada en %s (0 tokens cloud)", model)
        return LocalExecutionResult(
            output=output, executed_locally=True, model=model,
            reason=f"ejecutada en local con {model}",
        )
