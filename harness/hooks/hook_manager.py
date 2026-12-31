"""HookManager — Orquestador central de hooks.

Ejecuta los hooks registrados en el orden correcto y gestiona los resultados.
Los hooks CRITICAL pueden detener la operacion (fail-fast).
Los hooks LOW registran pero no bloquean.

Flujo de ejecucion:
1. PRE_TOOL hooks: Validacion antes de ejecutar herramienta.
2. Ejecucion de la herramienta.
3. POST_TOOL hooks: Validacion de resultados.
4. ON_EDIT hooks: Formateo/linting post-escritura.
5. ON_NOTIFICATION hooks: Eventos asincronos.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any

from harness.hooks.hook_registry import (
    HookPriority,
    HookRegistration,
    HookRegistry,
    HookType,
)

logger = logging.getLogger(__name__)


def _skipped_result(hook: HookRegistration) -> HookResult:
    """Construye el resultado SKIPPED de un hook deshabilitado.

    Args:
        hook: Registro del hook deshabilitado.

    Returns:
        HookResult con estado SKIPPED.
    """
    return HookResult(
        hook_name=hook.name,
        status=HookResultStatus.SKIPPED,
        message="Hook deshabilitado",
    )


def _blocked_result(hook: HookRegistration, duration: float) -> HookResult:
    """Construye el resultado BLOCKED de un hook que rechazó la operación.

    Args:
        hook: Registro del hook ejecutado.
        duration: Duración medida en milisegundos.

    Returns:
        HookResult con estado BLOCKED.
    """
    return HookResult(
        hook_name=hook.name,
        status=HookResultStatus.BLOCKED,
        duration_ms=duration,
        message=hook.description or "Hook rechazo la operacion",
    )


def _success_result(
    hook: HookRegistration, duration: float, data: dict[str, Any] | None
) -> HookResult:
    """Construye el resultado SUCCESS de un hook.

    Args:
        hook: Registro del hook ejecutado.
        duration: Duración medida en milisegundos.
        data: Datos devueltos por el hook si era dict.

    Returns:
        HookResult con estado SUCCESS.
    """
    return HookResult(
        hook_name=hook.name,
        status=HookResultStatus.SUCCESS,
        duration_ms=duration,
        message=hook.description or "Ejecutado exitosamente",
        data=data,
    )


class HookResultStatus(Enum):
    """Estado del resultado de ejecucion de un hook."""
    SUCCESS = auto()
    BLOCKED = auto()       # Hook critico rechazo la operacion
    ERROR = auto()         # Error inesperado durante ejecucion
    SKIPPED = auto()       # Hook deshabilitado o no aplicable


@dataclass
class HookResult:
    """Resultado de la ejecucion de un hook individual.

    Attributes:
        hook_name: Nombre del hook ejecutado.
        status: Estado de la ejecucion.
        duration_ms: Duracion en milisegundos.
        message: Mensaje descriptivo del resultado.
        data: Datos adicionales retornados por el hook.
    """
    hook_name: str
    status: HookResultStatus
    duration_ms: float = 0.0
    message: str = ""
    data: dict[str, Any] | None = None


@dataclass
class HookExecutionContext:
    """Contexto de ejecucion compartido entre hooks.

    Proporciona informacion sobre la operacion actual y permite
    a los hooks comunicarse entre si.

    Attributes:
        hook_type: Tipo de hook actual.
        tool_name: Nombre de la herramienta (si aplica).
        tool_args: Argumentos de la herramienta (si aplica).
        tool_result: Resultado de la herramienta (post_tool).
        file_path: Ruta del archivo afectado (on_edit).
        metadata: Datos adicionales compartidos entre hooks.
    """
    hook_type: HookType
    tool_name: str = ""
    tool_args: dict[str, Any] | None = None
    tool_result: Any | None = None
    file_path: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class HookManager:
    """Orquestador central de hooks.

    Gestiona la ejecucion de hooks en el orden correcto, mantiene
    el contexto compartido y reporta resultados agregados.

    Args:
        registry: Instancia de HookRegistry. Si es None, usa la default.
    """

    def __init__(self, registry: HookRegistry | None = None) -> None:
        """Inicializa el gestor de hooks.

        Args:
            registry: Registro de hooks a usar. Si es None, usa el singleton.
        """
        self._registry: HookRegistry = registry or HookRegistry.get_instance()
        self._cached_hooks: dict[HookType, list[HookRegistration]] = {}

    def execute_pre_tool(
        self,
        tool_name: str,
        tool_args: dict[str, Any] | None = None,
    ) -> list[HookResult]:
        """Ejecuta todos los hooks PRE_TOOL registrados.

        Los hooks CRITICAL pueden detener la ejecucion (fail-fast).
        Si un hook CRITICAL retorna BLOCKED, los hooks restantes se saltan.

        Args:
            tool_name: Nombre de la herramienta a ejecutar.
            tool_args: Argumentos de la herramienta.

        Returns:
            Lista de resultados de cada hook ejecutado.
        """
        ctx: HookExecutionContext = HookExecutionContext(
            hook_type=HookType.PRE_TOOL,
            tool_name=tool_name,
            tool_args=tool_args or {},
        )
        return self._execute_hooks(HookType.PRE_TOOL, ctx)

    def execute_post_tool(
        self,
        tool_name: str,
        tool_result: Any = None,
        tool_args: dict[str, Any] | None = None,
    ) -> list[HookResult]:
        """Ejecuta todos los hooks POST_TOOL registrados.

        Args:
            tool_name: Nombre de la herramienta ejecutada.
            tool_result: Resultado de la herramienta.
            tool_args: Argumentos originales de la herramienta.

        Returns:
            Lista de resultados de cada hook ejecutado.
        """
        ctx: HookExecutionContext = HookExecutionContext(
            hook_type=HookType.POST_TOOL,
            tool_name=tool_name,
            tool_result=tool_result,
            tool_args=tool_args or {},
        )
        return self._execute_hooks(HookType.POST_TOOL, ctx)

    def execute_on_edit(
        self,
        file_path: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[HookResult]:
        """Ejecuta todos los hooks ON_EDIT registrados.

        Args:
            file_path: Ruta del archivo modificado.
            metadata: Metadatos adicionales del cambio.

        Returns:
            Lista de resultados de cada hook ejecutado.
        """
        ctx: HookExecutionContext = HookExecutionContext(
            hook_type=HookType.ON_EDIT,
            file_path=file_path,
            metadata=metadata or {},
        )
        return self._execute_hooks(HookType.ON_EDIT, ctx)

    def execute_on_notification(
        self,
        notification_type: str,
        data: dict[str, Any] | None = None,
    ) -> list[HookResult]:
        """Ejecuta todos los hooks ON_NOTIFICATION registrados.

        Args:
            notification_type: Tipo de notificacion.
            data: Datos de la notificacion.

        Returns:
            Lista de resultados de cada hook ejecutado.
        """
        ctx: HookExecutionContext = HookExecutionContext(
            hook_type=HookType.ON_NOTIFICATION,
            tool_name=notification_type,
            metadata=data or {},
        )
        return self._execute_hooks(HookType.ON_NOTIFICATION, ctx)

    def _execute_hooks(
        self, hook_type: HookType, ctx: HookExecutionContext
    ) -> list[HookResult]:
        """Ejecuta todos los hooks de un tipo en orden de prioridad.

        Optimizaciones de rendimiento:
        - Cache de hooks por tipo (_cached_hooks) para evitar sorted() repetido.
        - Solo mide con perf_counter si priority <= HIGH (CRITICAL/HIGH).
        - NORMAL/LOW saltan medicion para reducir overhead en hooks no criticos.

        Args:
            hook_type: Tipo de hook a ejecutar.
            ctx: Contexto de ejecucion compartido.

        Returns:
            Lista de resultados ordenada por prioridad.
        """
        # Cache: evitar sorted() y get_hooks() repetido en cada llamada
        if hook_type not in self._cached_hooks:
            self._cached_hooks[hook_type] = self._registry.get_hooks(hook_type)
        hooks: list[HookRegistration] = self._cached_hooks[hook_type]
        results: list[HookResult] = []
        for hook in hooks:
            hook_result, should_break = self._run_single_hook(hook, ctx)
            results.append(hook_result)
            if should_break:
                break
        return results

    def _run_single_hook(
        self, hook: HookRegistration, ctx: HookExecutionContext
    ) -> tuple[HookResult, bool]:
        """Ejecuta un hook, mide su duración y maneja excepciones.

        Args:
            hook: Registro del hook a ejecutar.
            ctx: Contexto de ejecución compartido.
        Returns:
            Tupla (resultado, debe_detener) para el bucle de ejecución.
        """
        if not hook.enabled:
            return _skipped_result(hook), False
        _measure: bool = hook.priority.value <= HookPriority.HIGH.value
        _start: float = time.perf_counter() if _measure else 0.0
        try:
            hook_result: Any = hook.func(ctx)
            _duration: float = (time.perf_counter() - _start) * 1000 if _measure else 0.0
            result, should_break = self._handle_hook_outcome(hook, hook_result, _duration)
            if not should_break:
                logger.debug(
                    "[HookManager] Hook '%s' %s (%dms)",
                    hook.name,
                    "BLOQUEO" if hook_result is False else "OK",
                    _duration,
                )
            return result, should_break
        except Exception as exc:  # noqa: BLE001
            _duration = (time.perf_counter() - _start) * 1000 if _measure else 0.0
            return self._handle_hook_error(hook, exc, _duration)

    def _handle_hook_outcome(
        self, hook: HookRegistration, hook_result: Any, duration: float
    ) -> tuple[HookResult, bool]:
        """Construye el resultado del hook y decide si debe detener el bucle.

        Args:
            hook: Registro del hook ejecutado.
            hook_result: Resultado crudo devuelto por el hook.
            duration: Duración medida en milisegundos.

        Returns:
            Tupla (resultado, debe_detener).
        """
        if hook_result is False:
            if hook.priority == HookPriority.CRITICAL:
                logger.warning(
                    "[HookManager] Hook CRITICAL '%s' BLOQUEO operacion (%dms)",
                    hook.name, duration,
                )
                return _blocked_result(hook, duration), True
            return _blocked_result(hook, duration), False
        data = hook_result if isinstance(hook_result, dict) else None
        return _success_result(hook, duration, data), False

    def _handle_hook_error(
        self, hook: HookRegistration, exc: Exception, duration: float
    ) -> tuple[HookResult, bool]:
        """Registra el error del hook y decide si debe detener el bucle.

        Args:
            hook: Registro del hook ejecutado.
            exc: Excepción capturada.
            duration: Duración medida en milisegundos.

        Returns:
            Tupla (resultado, debe_detener).
        """
        result = HookResult(
            hook_name=hook.name,
            status=HookResultStatus.ERROR,
            duration_ms=duration,
            message=f"Error: {exc}",
        )
        logger.error("[HookManager] Hook '%s' error: %s", hook.name, exc)
        return result, hook.priority == HookPriority.CRITICAL

    def has_blocked(self, results: list[HookResult]) -> bool:
        """Verifica si algun hook bloqueo la operacion.

        Args:
            results: Lista de resultados de hooks.

        Returns:
            True si al menos un hook BLOCKED la operacion.
        """
        return any(r.status == HookResultStatus.BLOCKED for r in results)

    def has_errors(self, results: list[HookResult]) -> bool:
        """Verifica si algun hook tuvo errores.

        Args:
            results: Lista de resultados de hooks.

        Returns:
            True si al menos un hook tuvo ERROR.
        """
        return any(r.status == HookResultStatus.ERROR for r in results)
