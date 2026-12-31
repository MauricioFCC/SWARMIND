"""Mixin de ejecucion y contadores del ``LocalExecutor``.

WHAT: seleccion de backend/modelo, fallback cloud, batch y gobernador.
WHY: separar el flujo de ejecucion de la fachada sin ciclos de imports.
WHERE: heredado por ``LocalExecutor`` en ``local_executor``.
"""

from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING, Any

from harness.model_router.local_executor_rules import (
    LocalExecutionResult,
    _fits_vram_for,
    is_closed_task,
)
from harness.model_router.request_governor import RequestGovernor
from harness.model_router.vram_guard import free_vram_mb

logger = logging.getLogger("harness.model_router.local_executor")


class _LocalExecutorCoreMixin:
    """Orquestacion local/cloud, contadores y ejecucion en lote."""

    _client: Any
    _tiers: Any
    _unsloth: Any
    _unsloth_model: Any
    _vram_check: Any
    _free_vram: Any
    _backend_manager: Any
    _governor: RequestGovernor
    _allow_open_tasks: bool
    _max_parallel: int
    _counter_lock: Any
    _local_tasks: int
    _cloud_tasks: int

    if TYPE_CHECKING:
        def _maybe_degrade(self, model: str, free: int | None) -> str: ...

        def _window_guard(self, model: str, task: str) -> LocalExecutionResult | None: ...

        def _generate_locally(
            self, task: str, model: str, free: int | None, tier: object
        ) -> LocalExecutionResult: ...

    def __init__(
        self, client: Any, tiers: Any, unsloth_client: Any = None,
        unsloth_model: Any = None, vram_check: Any = None,
        free_vram: Any = None, backend_manager: Any = None,
        allow_open_tasks: bool = False, max_parallel: int = 2,
        governor: RequestGovernor | None = None,
    ) -> None:
        """Inicializa el ejecutor con cliente, router y backend preferente.

        Args:
            client: Cliente Ollama con is_available() y generate().
            tiers: Router con tier_for_task() y model_for().
            unsloth_client: Cliente Unsloth opcional (primero en orden).
            unsloth_model: Override de modelo Unsloth (None = auto).
            vram_check: Gate anti-OOM inyectable (None = guard real).
            free_vram: Proveedor de VRAM libre inyectable (None = nvidia-smi);
                los tests lo fijan para ser hermeticos.
            backend_manager: Gestor de ciclo de vida (ensure_running/
                ensure_model) opcional para arrancar el backend si cayo.
            allow_open_tasks: Politica por defecto para tareas abiertas
                (False = solo la allowlist cerrada).
            max_parallel: Workers del fan-out de ``execute_batch`` (>= 1).
            governor: Governor anti-tormenta (None = uno nuevo; su semaforo
                es el global del proceso: max-1 inferencia local a la vez).
        """
        self._init_state(
            client, tiers, unsloth_client, unsloth_model, vram_check,
            free_vram, backend_manager, governor, allow_open_tasks, max_parallel,
        )

    def _init_state(
        self, client: Any, tiers: Any, unsloth_client: Any, unsloth_model: Any,
        vram_check: Any, free_vram: Any, backend_manager: Any,
        governor: RequestGovernor | None, allow_open_tasks: bool, max_parallel: int,
    ) -> None:
        """Asigna el estado interno del ejecutor con sus defaults."""
        self._client = client
        self._tiers = tiers
        self._unsloth = unsloth_client
        self._unsloth_model = unsloth_model
        self._vram_check = vram_check or _fits_vram_for
        self._free_vram = free_vram or free_vram_mb
        self._backend_manager = backend_manager
        self._governor = governor if governor is not None else RequestGovernor()
        self._allow_open_tasks = allow_open_tasks
        # Acotar a >= 1: ThreadPoolExecutor exige max_workers >= 1.
        self._max_parallel = max(1, max_parallel)
        self._counter_lock = threading.Lock()
        self._local_tasks = 0
        self._cloud_tasks = 0

    def _ensure_backend(self) -> bool:
        """Intenta levantar el backend local si el cliente no responde.

        Idempotente: delega en ``backend_manager.ensure_running()`` y
        re-verifica ``client.is_available()``. Sin manager devuelve False
        (comportamiento previo: fallback a cloud).

        Returns:
            True si el cliente quedo disponible tras el intento.
        """
        if self._backend_manager is None:
            return False
        try:
            if not self._backend_manager.ensure_running():
                return False
        except Exception as exc:  # noqa: BLE001 - fallback a cloud, no crash
            logger.warning(
                "local_executor: backend_manager no pudo arrancar el backend "
                "(%s); fallback a cloud", exc,
            )
            return False
        return bool(self._client.is_available())

    def _ensure_model(self, model: str) -> bool:
        """Pide al backend precargar el modelo (arranque + swap de VRAM).

        Delega en ``backend_manager.ensure_model()``; sin manager devuelve
        True (no hay nada que garantizar). Nunca lanza: un fallo degrada a
        fallback cloud con log accionable.

        Args:
            model: Id del modelo local a precargar.

        Returns:
            True si el modelo quedo cargado (o no hay manager); False si el
            backend no pudo servirlo.
        """
        if self._backend_manager is None:
            return True
        try:
            return bool(self._backend_manager.ensure_model(model))
        except Exception as exc:  # noqa: BLE001 - fallback a cloud, no crash
            logger.warning(
                "local_executor: backend_manager no pudo precargar %s "
                "(%s); fallback a cloud", model, exc,
            )
            return False

    @property
    def local_tasks(self) -> int:
        """Tareas ejecutadas en local (metrica de ahorro)."""
        return self._local_tasks

    @property
    def cloud_tasks(self) -> int:
        """Tareas derivadas a cloud (metrica)."""
        return self._cloud_tasks

    def execute(self, task: str, allow_open: bool | None = None) -> LocalExecutionResult:
        """Ejecuta la tarea en local si es cerrada, si no deriva a cloud.

        Contrato: NUNCA lanza (B2). La allowlist se evalua fuera del try; toda
        la seleccion + ejecucion (backend, tier, ventana, VRAM y generacion)
        ocurre dentro de un try/except, de modo que un fallo inesperado
        (p. ej. `free_vram` sin nvidia-smi) deriva a cloud con reason
        accionable en lugar de propagar.

        Args:
            task: Descripcion de la tarea.
            allow_open: Override de la politica de tareas abiertas para esta
                llamada; None usa ``self._allow_open_tasks``.

        Returns:
            LocalExecutionResult (nunca lanza).
        """
        with self._governor.slot() as held:
            if not held:
                return self._to_cloud(
                    "WHAT: governor local ocupado por otra inferencia (timeout). "
                    "WHY: max-1 inferencia local a la vez (anti-swap/TDR). "
                    "WHERE: LocalExecutor.execute. NO reintentar en loop: ir a cloud."
                )
            return self._execute_guarded(task, allow_open)

    def _execute_guarded(self, task: str, allow_open: bool | None) -> LocalExecutionResult:
        """Cuerpo de ``execute`` con el slot del governor ya tomado.

        Args:
            task: Descripcion de la tarea.
            allow_open: Override de tareas abiertas (None = default).

        Returns:
            LocalExecutionResult (nunca lanza).
        """
        if allow_open is None:
            allow_open = self._allow_open_tasks
        if not allow_open and not is_closed_task(task):
            return self._to_cloud(
                "tarea abierta: no esta en la allowlist cerrada (cloud)"
            )
        try:
            return self._select_and_execute(task)
        except Exception as exc:  # noqa: BLE001 - contrato: nunca lanza
            return self._unexpected_failure(exc)

    def execute_batch(self, tasks: list[str]) -> list[LocalExecutionResult]:
        """Ejecuta varias tareas locales en paralelo preservando el orden.

        Toma el slot del governor UNA vez para todo el batch (max-1
        inferencia local a la vez frente a otros ejecutores/managers) y el
        fan-out interno sigue concurrente con
        ``ThreadPoolExecutor(max_workers=self._max_parallel)``; ``pool.map``
        conserva el orden de entrada. Los puntos de inferencia NO re-adquieren
        el slot (el semaforo no es reentrante). Los contadores de ahorro se
        actualizan bajo lock (thread-safe). Contrato: NUNCA lanza.

        Args:
            tasks: Descripciones de tarea a ejecutar.

        Returns:
            Lista de resultados en el mismo orden que ``tasks`` (vacia si no
            hay tareas; toda a cloud si el slot no se obtuvo).
        """
        if not tasks:
            return []
        with self._governor.slot() as held:
            if not held:
                return [self._batch_busy_result() for _ in tasks]
            with ThreadPoolExecutor(max_workers=self._max_parallel) as pool:
                return list(pool.map(self._safe_execute, tasks))

    def _batch_busy_result(self) -> LocalExecutionResult:
        """Resultado cloud cuando el batch no obtuvo el slot (ya logueado)."""
        return self._to_cloud(
            "WHAT: governor local ocupado por otra inferencia (timeout). "
            "WHY: max-1 inferencia local a la vez (anti-swap/TDR). "
            "WHERE: LocalExecutor.execute_batch. NO reintentar en loop: ir a cloud."
        )

    def _safe_execute(self, task: str) -> LocalExecutionResult:
        """Ejecuta una tarea sin propagar excepciones (contrato del batch).

        El slot ya lo tomo ``execute_batch`` para todo el batch (no se
        re-adquiere aqui: el semaforo no es reentrante).

        Args:
            task: Descripcion de la tarea.

        Returns:
            Resultado local o cloud; nunca lanza.
        """
        try:
            return self._execute_guarded(task, None)
        except Exception as exc:  # noqa: BLE001 - contrato: nunca lanza
            return self._unexpected_failure(exc)

    def _select_and_execute(self, task: str) -> LocalExecutionResult:
        """Selecciona backend/modelo y ejecuta la tarea cerrada.

        Orden de gates: Unsloth? -> Ollama disponible? -> tier no-None? ->
        cabe en ventana (anti-loop)? -> VRAM? -> backend precarga? -> generar.

        Args:
            task: Tarea cerrada ya validada por la allowlist.

        Returns:
            Resultado local o cloud con la reason de cada gate.
        """
        unsloth_out = self._try_unsloth(task)
        if unsloth_out is not None:
            return unsloth_out
        if not self._client.is_available() and not self._ensure_backend():
            return self._to_cloud("backend local no disponible: fallback a cloud")
        tier = self._tiers.tier_for_task(task)
        if tier is None:
            return self._to_cloud(
                "tarea frontier-only: requiere cloud (TKN justificado)"
            )
        model = self._tiers.model_for(tier)
        free = self._free_vram()
        model = self._maybe_degrade(model, free)
        window_guard = self._window_guard(model, task)
        if window_guard is not None:
            return window_guard
        return self._vram_and_generate(task, model, free, tier)

    def _vram_and_generate(
        self, task: str, model: str, free: int | None, tier: object
    ) -> LocalExecutionResult:
        """Aplica los gates de VRAM/backend y genera en local.

        Args:
            task: Tarea cerrada ya validada por la allowlist.
            model: Modelo tras la degradación por VRAM.
            free: VRAM libre en MB (None = sin dato).
            tier: Tier decidido para la tarea.

        Returns:
            Resultado local o cloud con la reason del gate que falle.
        """
        if not self._vram_check(model):
            return self._to_cloud(
                f"VRAM insuficiente para {model} (anti-OOM): fallback a cloud"
            )
        if self._backend_manager is not None and not self._ensure_model(model):
            return self._to_cloud(
                f"backend no pudo precargar {model}: fallback a cloud"
            )
        return self._generate_locally(task, model, free, tier)

    def _to_cloud(self, reason: str) -> LocalExecutionResult:
        """Registra la derivacion y devuelve un resultado cloud.

        Args:
            reason: Motivo accionable del fallback.

        Returns:
            LocalExecutionResult no-local con el motivo.
        """
        self._count_cloud()
        return LocalExecutionResult(
            output="", executed_locally=False, reason=reason
        )

    def _count_local(self) -> None:
        """Incrementa el contador de tareas locales de forma thread-safe."""
        with self._counter_lock:
            self._local_tasks += 1

    def _count_cloud(self) -> None:
        """Incrementa el contador de derivaciones a cloud (thread-safe)."""
        with self._counter_lock:
            self._cloud_tasks += 1

    def _unexpected_failure(self, exc: Exception) -> LocalExecutionResult:
        """Deriva a cloud ante un fallo inesperado (contrato: nunca lanza).

        Args:
            exc: Excepcion capturada en la seleccion/ejecucion local.

        Returns:
            LocalExecutionResult cloud con reason WHAT/WHY/WHERE.
        """
        logger.warning(
            "local_executor: WHAT=la ruta local no se pudo completar; "
            "WHY=%s; WHERE=LocalExecutor.execute; fallback a cloud", exc,
        )
        return self._to_cloud(
            "WHAT: la ruta local no se pudo completar; "
            f"WHY: {exc}; WHERE: LocalExecutor.execute; fallback a cloud"
        )
