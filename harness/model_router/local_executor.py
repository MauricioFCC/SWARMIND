"""local_executor.py — Cierra el loop: triviales se EJECUTAN en local (ADR-0077).

WHAT: Ejecuta tareas cerradas (resumir/formatear/extraer/traducir/contar/
convertir/listar) en el modelo local del tier decidido, con allowlist
estricta y fallback a cloud ante cualquier fallo.
WHY: Auditoria 2026-09-08 — la DECISION trivial->local era correcta
(10/10, run.py:420 vivo) pero OllamaClient.generate no tenia callers
productivos: el modelo externo hacia el trabajo y el routing era solo
telemetria. Cerrar el loop convierte triviales en 0 tokens cloud.
WHERE: `run_commands` tras `_apply_model_routing` cuando source == local;
cualquier fan-out de micro-tareas cerradas.

Uso:
    ex = LocalExecutor(OllamaClient(), OllamaTierRouter(client))
    out = ex.execute("resume esto en 2 lineas")
    if out.executed_locally: usar(out.output)  # 0 tokens cloud
"""


from __future__ import annotations

import logging
import re  # noqa: F401
import threading  # noqa: F401
from collections import Counter
from concurrent.futures import ThreadPoolExecutor  # noqa: F401
from dataclasses import dataclass  # noqa: F401

from harness.model_router.fleet_manifest import FLEET  # noqa: F401
from harness.model_router.gpu_guard import (  # noqa: F401
    pick_safe_model,
    safe_num_ctx,
    should_degrade,
)
from harness.model_router.local_executor_core import _LocalExecutorCoreMixin
from harness.model_router.local_executor_generation import _LocalExecutorGenerationMixin
from harness.model_router.local_executor_rules import (  # noqa: F401
    _CLOSED_TASK_FALSE_POSITIVES,
    _CLOSED_TASK_RE,
    _FINANCE_ACCOUNT_CONTEXT,
    _FINANCE_ACCOUNT_RE,
    _FINANCE_CONTEXT_SIGNALS,
    _LOCAL_TEXT_TIERS,
    CLOSED_TASK_NUM_PREDICT,
    CLOSED_TASK_PATTERNS,
    CLOSED_TASK_PREFIX,
    CLOSED_TASK_THINK,
    MAX_REPEAT_RATIO,
    MIN_LOCAL_OUTPUT_CHARS,
    LocalExecutionResult,
    _fits_vram_for,
    _has_finance_context,
    _tier_keep_alive,
    is_closed_task,
)
from harness.model_router.model_windows import fits_in_window  # noqa: F401
from harness.model_router.request_governor import RequestGovernor  # noqa: F401
from harness.model_router.vram_guard import (  # noqa: F401
    fits_in_vram,
    footprint_mb,
    free_vram_mb,
)

logger = logging.getLogger("harness.model_router.local_executor")


def _is_degenerate_output(output: str) -> bool:
    """True si la salida es vacia, enana o repetitiva (verificacion final)."""
    text = output.strip()
    if len(text) < MIN_LOCAL_OUTPUT_CHARS:
        return True
    top_count = Counter(text).most_common(1)[0][1]
    return top_count / len(text) > MAX_REPEAT_RATIO


class LocalExecutor(_LocalExecutorGenerationMixin, _LocalExecutorCoreMixin):
    """Ejecutor de tareas cerradas en modelos locales con fallback a cloud.

    Orden de backends: Unsloth (si se inyecta y esta disponible) ->
    Ollama -> cloud. Unsloth primero porque sirve modelos que Ollama no
    carga (forks/quants propios) con el mismo dialecto.

    Args:
        client: OllamaClient (o compatible con is_available/generate).
        tiers: OllamaTierRouter (o compatible con tier_for_task/model_for).
        unsloth_client: UnslothClient opcional (is_available/list_models/
            generate). None = solo Ollama.
        unsloth_model: Modelo a usar en Unsloth (None = primero servido).
        vram_check: Gate anti-OOM (model -> bool). Default el guard real;
            inyectar lambda en tests (hermeticos sin GPU).
        backend_manager: Gestor de ciclo de vida del backend (llama-swap).
            Si el cliente no esta disponible, se le pide arrancarlo y
            precargar el modelo (None = no hay autostart, comportamiento
            previo).
        allow_open_tasks: True = permitir tareas abiertas en local (no solo
            la allowlist cerrada). Default False (retrocompatible).
        max_parallel: Maximo de tareas concurrentes de ``execute_batch``
            (default 4; se acota a >= 1 para no romper el pool).
    """

    def _try_unsloth(self, task: str) -> LocalExecutionResult | None:
        """Intenta ejecutar en Unsloth (preferente sobre Ollama).

        Gatea VRAM ANTES de generar: el llama-server carga el modelo al
        servir (sin keep_alive como Ollama) y con Ollama residente + 8GB
        un modelo grande revienta la GPU (nvlddmkm 153). Si no cabe, None
        para seguir a Ollama/cloud (que tienen su propio guard).

        Args:
            task: Tarea cerrada ya validada.

        Returns:
            Resultado si Unsloth respondio, None para seguir a Ollama.
        """
        if self._unsloth is None:
            return None
        generated = self._unsloth_generate(task)
        if generated is None:
            return None
        return self._unsloth_result(*generated)

    def _unsloth_generate(self, task: str) -> tuple[str, str] | None:
        """Intenta generar en Unsloth con gate de VRAM y manejo de fallos.

        Args:
            task: Tarea cerrada ya validada.

        Returns:
            Tupla (modelo, salida) o None si no disponible/falla/no cabe.
        """
        try:
            if not self._unsloth.is_available():
                return None
            model = self._unsloth_model
            if model is None:
                models = self._unsloth.list_models()
                if not models:
                    return None
                model = models[0]
            if not self._vram_check(f"unsloth:{model}"):
                logger.warning(
                    "local_executor: Unsloth %s no cabe en VRAM "
                    "(anti-OOM), sigue Ollama", model,
                )
                return None
            output = self._unsloth.generate(model, task)
        except Exception as exc:  # noqa: BLE001 - fallback a Ollama, no crash
            logger.warning("local_executor: Unsloth fallo (%s), sigue Ollama", exc)
            return None
        return model, str(output)

    def _unsloth_result(self, model: str, output: str) -> LocalExecutionResult | None:
        """Valida la salida de Unsloth y arma el resultado local.

        Args:
            model: Id del modelo Unsloth usado.
            output: Salida generada por Unsloth.

        Returns:
            Resultado local o None si la salida es degenerada.
        """
        if _is_degenerate_output(output):
            logger.warning(
                "local_executor: Unsloth %s devolvio salida degenerada, "
                "sigue Ollama", model,
            )
            return None
        self._count_local()
        logger.info("local_executor: tarea cerrada en Unsloth %s (0 tokens cloud)", model)
        return LocalExecutionResult(
            output=output, executed_locally=True, model=f"unsloth:{model}",
            reason=f"ejecutada en Unsloth con {model}",
        )
