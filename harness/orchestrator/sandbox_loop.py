"""

Sandbox Loop Autonomo — Quality Gate - Sandbox Loop

Orquesta el bucle autonomo de calidad para codigo generado por agentes:

1. El @software-engineer genera codigo
2. El SandboxLoop ejecuta ``pytest`` (o el comando configurado) via MCPExecutor
3. Si los tests PASAN:
   - Se notifica a @quality-gate para revision final de seguridad
4. Si los tests FALLAN:
   - Se envia mensaje de error a @software-engineer
   - Se cuenta la iteracion en el AgentBus
   - Si el circuit breaker se dispara (max_iterations alcanzado):
     - Se escala a humano (canal #escalations)
     - Se registra una leccion en asi_cognition_store

Ejemplo de uso::

    loop = SandboxLoop()
    exito, resultado = loop.run_autonomous(
        task_id="abc123",
        code="def test_foo(): assert 1 + 1 == 2",
        test_command="pytest",
        max_iterations=5,
    )
"""
from __future__ import annotations

import logging
from typing import Any

from harness.evolve_loop.cognition_sync import CognitionSync
from harness.memory_rag.lance_vector_store import LanceVectorStore
from harness.orchestrator.agent_bus import AgentBus
from harness.tools_sandbox.mcp_executor import MCPExecutor, SandboxResult

EMBEDDING_DIM = 384

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

_DEFAULT_CHANNEL = "#swe-sandbox"
_DEFAULT_MAX_ITERATIONS = 5
_DEFAULT_TEST_COMMAND = "pytest"


# ---------------------------------------------------------------------------
# SandboxLoop
# ---------------------------------------------------------------------------


class SandboxLoop:
    """Bucle autonomo de calidad para codigo generado por agentes.

    Orquesta el ciclo: test -> exito|fallo -> notificacion -> iteracion -> escalacion.
    Integra AgentBus para mensajeria, MCPExecutor para ejecucion de tests,
    Circuit Breaker para control de iteraciones y CognitionSync para registrar
    lecciones aprendidas.
    """

    def __init__(
        self,
        vector_store: LanceVectorStore | None = None,
        agent_bus: AgentBus | None = None,
        executor: MCPExecutor | None = None,
        cognition: CognitionSync | None = None,
    ) -> None:
        """
        Args:
            vector_store: Instancia de LanceVectorStore. Por defecto crea una nueva.
            agent_bus: Instancia de AgentBus. Por defecto crea una nueva.
            executor: Instancia de MCPExecutor. Por defecto crea una nueva.
            cognition: Instancia de CognitionSync. Por defecto crea una nueva.
        """
        self.store = vector_store or LanceVectorStore()
        self.bus = agent_bus or AgentBus(vector_store=self.store)
        self.executor = executor or MCPExecutor()
        self.cognition = cognition or CognitionSync(vector_store=self.store)

    # ------------------------------------------------------------------
    # API publica
    # ------------------------------------------------------------------

    def _run_test_safely(self, code: str, test_command: str) -> SandboxResult:
        """Ejecuta el test via MCPExecutor capturando errores inesperados."""
        try:
            return self.executor.run_test(code, test_type=test_command)
        except Exception as exc:
            logger.exception("Error en MCPExecutor.run_test")
            return SandboxResult(
                success=False,
                output="",
                error=f"Error en el sandbox executor: {exc}",
                execution_time=0.0,
            )

    def _notify_passed_cycle(
        self,
        channel: str,
        task_description: str,
        task_id: str | None,
        code: str,
        result: SandboxResult,
    ) -> None:
        """Notifica exito a quality-gate y loguea la finalizacion."""
        self._notify_quality_gate(
            channel=channel,
            task_description=task_description,
            task_id=task_id,
            code=code,
            output=result.output,
            execution_time=result.execution_time,
        )
        logger.info(
            "SandboxCycle EXITO task=%s (%.2fs)",
            task_id or "?", result.execution_time,
        )

    def _notify_failed_cycle(
        self,
        channel: str,
        task_description: str,
        task_id: str | None,
        code: str,
        result: SandboxResult,
    ) -> int:
        """Notifica el fallo a software-engineer y retorna la iteracion."""
        iteration = self.bus.count_iterations(task_id) + 1 if task_id else 1
        self._notify_software_engineer(
            channel=channel,
            task_description=task_description,
            task_id=task_id,
            code=code,
            iteration=iteration,
            error=result.error,
            execution_time=result.execution_time,
        )
        return iteration

    def _check_cycle_circuit_breaker(
        self,
        channel: str,
        task_description: str,
        task_id: str | None,
        code: str,
        result: SandboxResult,
        iteration: int,
    ) -> None:
        """Escala si el circuit breaker se dispara; si no, loguea el fallo."""
        if task_id and self.bus.check_circuit_breaker(
            task_id, max_iterations=_DEFAULT_MAX_ITERATIONS,
        ):
            self._handle_escalation(
                task_id=task_id,
                task_description=task_description,
                code=code,
                iteration=iteration,
                last_error=result.error,
                channel=channel,
            )
            logger.warning(
                "SandboxCycle CIRCUIT BREAKER task=%s iter=%d",
                task_id, iteration,
            )
            return
        logger.info(
            "SandboxCycle FALLO task=%s iter=%d (%.2fs)",
            task_id or "?", iteration, result.execution_time,
        )

    def execute_cycle(
        self,
        task_description: str,
        code: str,
        test_command: str = _DEFAULT_TEST_COMMAND,
        task_id: str | None = None,
        channel: str = _DEFAULT_CHANNEL,
    ) -> tuple[bool, SandboxResult]:
        """Ejecuta un ciclo completo del sandbox."""
        logger.info(
            "SandboxCycle iniciado para task=%s command=%s",
            task_id or "sin-task", test_command,
        )
        result = self._run_test_safely(code, test_command)
        if result.success:
            self._notify_passed_cycle(
                channel, task_description, task_id, code, result
            )
            return True, result
        iteration = self._notify_failed_cycle(
            channel, task_description, task_id, code, result
        )
        self._check_cycle_circuit_breaker(
            channel, task_description, task_id, code, result, iteration
        )
        return False, result

    def run_autonomous(self, task_id: str, code: str = "",
                       test_command: str = _DEFAULT_TEST_COMMAND,
                       max_iterations: int = _DEFAULT_MAX_ITERATIONS,
                       channel: str = _DEFAULT_CHANNEL) -> tuple[bool, SandboxResult | None]:
        """Bucle autonomo completo hasta exito o escalacion.

        Returns:
            Tupla (exito, ultimo resultado); True si los tests pasaron.
        """
        logger.info(
            "SandboxLoop.run_autonomous task=%s max_iter=%d channel=%s",
            task_id, max_iterations, channel,
        )
        if not code:
            self._post_missing_code_notice(task_id, channel)
            return False, None
        return self._iterate_cycles(
            task_id, code, test_command, max_iterations, channel,
        )

    def _post_missing_code_notice(self, task_id: str, channel: str) -> None:
        """Avisa al canal que la tarea arranco sin codigo y loguea warning."""
        logger.warning(
            "SandboxLoop: codigo vacio para task=%s. "
            "Notificando al canal y saliendo.", task_id,
        )
        self.bus.post_message(
            channel=channel,
            from_agent="@sandbox",
            to_agent="@software-engineer",
            message=(
                f"[SandboxLoop] Tarea {task_id} iniciada sin codigo.\n"
                f"Esperando que @software-engineer genere el codigo para testear."
            ),
            message_type="notification",
            task_id=task_id,
            iteration=0,
        )

    def _iterate_cycles(
        self, task_id: str, code: str, test_command: str,
        max_iterations: int, channel: str,
    ) -> tuple[bool, SandboxResult | None]:
        """Ejecuta ciclos hasta exito, circuit breaker o agotar iteraciones."""
        last_result: SandboxResult | None = None
        for iteration in range(1, max_iterations + 1):
            logger.info(
                "SandboxLoop iteracion %d/%d para task=%s",
                iteration, max_iterations, task_id,
            )
            exito, last_result = self.execute_cycle(
                task_description=f"Task {task_id} (iter {iteration})",
                code=code, test_command=test_command,
                task_id=task_id, channel=channel,
            )
            if exito:
                logger.info(
                    "SandboxLoop COMPLETADO con exito task=%s tras %d iteraciones",
                    task_id, iteration,
                )
                return True, last_result
            if self.bus.check_circuit_breaker(task_id, max_iterations):
                logger.warning(
                    "SandboxLoop CIRCUIT BREAKER task=%s en iteracion %d",
                    task_id, iteration,
                )
                return False, last_result
        return self._finish_exhausted(task_id, code, max_iterations, last_result, channel)

    def _finish_exhausted(
        self, task_id: str, code: str, max_iterations: int,
        last_result: SandboxResult | None, channel: str,
    ) -> tuple[bool, SandboxResult | None]:
        """Loguea agotamiento y escala al humano tras max_iterations."""
        logger.warning(
            "SandboxLoop AGOTADO task=%s tras %d iteraciones sin exito",
            task_id, max_iterations,
        )
        self._handle_escalation(
            task_id=task_id,
            task_description=f"Task {task_id}",
            code=code,
            iteration=max_iterations,
            last_error=last_result.error if last_result else "Desconocido",
            channel=channel,
        )
        return False, last_result

    # ------------------------------------------------------------------
    # Metodos internos: notificaciones
    # ------------------------------------------------------------------

    def _notify_quality_gate(
        self,
        channel: str,
        task_description: str,
        task_id: str | None,
        code: str,
        output: str,
        execution_time: float,
    ) -> str:
        """Notifica a @quality-gate que los tests pasaron."""
        msg = (
            f"✅ Tests SUPERADOS para: {task_description}\n\n"
            f"```\n{output[:1500]}\n```\n\n"
            f"Tiempo de ejecucion: {execution_time:.2f}s\n"
            f"Se requiere revision final de @quality-gate."
        )
        attachments = [code] if code else None
        return self.bus.post_message(
            channel=channel,
            from_agent="@sandbox",
            to_agent="@quality-gate",
            message=msg,
            message_type="response",
            task_id=task_id,
            attachments=attachments,
        )

    def _notify_software_engineer(
        self,
        channel: str,
        task_description: str,
        task_id: str | None,
        code: str,
        iteration: int,
        error: str,
        execution_time: float,
    ) -> str:
        """Notifica a @software-engineer que los tests fallaron."""
        msg = (
            f"❌ Tests FALLIDOS (intento {iteration}) para: {task_description}\n\n"
            f"```\n{error[:1500]}\n```\n\n"
            f"Tiempo de ejecucion: {execution_time:.2f}s\n"
            f"@software-engineer debe corregir el codigo."
        )
        attachments = [code] if code else None
        return self.bus.post_message(
            channel=channel,
            from_agent="@sandbox",
            to_agent="@software-engineer",
            message=msg,
            message_type="error",
            task_id=task_id,
            iteration=iteration,
            attachments=attachments,
        )

    def _handle_escalation(
        self,
        task_id: str,
        task_description: str,
        code: str,
        iteration: int,
        last_error: str,
        channel: str,
    ) -> None:
        """Maneja la escalacion cuando el circuit breaker se dispara.

        Envia mensaje al canal humano y registra leccion en cognition.
        """
        self._escalate_to_human(
            task_id, task_description, iteration, last_error, channel,
        )
        self._register_escalation_lesson(
            task_id, task_description, iteration, last_error,
        )

    def _escalate_to_human(
        self, task_id: str, task_description: str, iteration: int,
        last_error: str, channel: str,
    ) -> None:
        """Envia el mensaje de escalacion al canal humano."""
        escalation_msg = (
            f"ðŸš¨ CIRCUIT BREAKER DISPARADO para tarea: {task_id}\n\n"
            f"Descripcion: {task_description}\n"
            f"Intentos fallidos: {iteration}\n"
            f"Ultimo error: {last_error[:500]}\n\n"
            f"Se requiere intervencion humana urgente."
        )
        self.bus.post_message(
            channel=channel,
            from_agent="@sandbox",
            to_agent="@human",
            message=escalation_msg,
            message_type="escalation",
            task_id=task_id,
            iteration=iteration,
        )

    def _register_escalation_lesson(
        self, task_id: str, task_description: str, iteration: int,
        last_error: str,
    ) -> None:
        """Registra la leccion de escalacion en el cognition store."""
        try:
            self.cognition.add_lesson(
                title=f"Circuit Breaker - Task {task_id}",
                content=(
                    f"El circuit breaker se disparo para la tarea {task_id} "
                    f"tras {iteration} intentos fallidos.\n\n"
                    f"Descripcion: {task_description}\n"
                    f"Ultimo error: {last_error[:500]}\n\n"
                    f"Se requiere intervencion humana."
                ),
                domain="harness.sandbox",
                tags=["circuit-breaker", "escalation", task_id],
                metrics={
                    "task_id": task_id,
                    "iterations": iteration,
                    "max_iterations": _DEFAULT_MAX_ITERATIONS,
                },
            )
            logger.info("Leccion de escalacion registrada en cognition para task=%s", task_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "No se pudo registrar leccion de escalacion: %s", exc,
            )

    # ------------------------------------------------------------------
    # Metodos de utilidad
    # ------------------------------------------------------------------

    def get_status(self, task_id: str) -> dict[str, Any]:
        """Retorna el estado actual del sandbox para una tarea.

        Args:
            task_id: ID de la tarea.

        Returns:
            Dict con: error_count, circuit_breaker_open, ultimo_mensaje.
        """
        error_count = self.bus.count_iterations(task_id)
        circuit_open = self.bus.check_circuit_breaker(task_id)
        ultimo = self._last_message(task_id)
        return {
            "task_id": task_id,
            "error_count": error_count,
            "circuit_breaker_open": circuit_open,
            "max_iterations": _DEFAULT_MAX_ITERATIONS,
            "ultimo_mensaje": ultimo,
        }

    def _last_message(self, task_id: str) -> dict[str, Any] | None:
        """Recupera el ultimo mensaje del log de la tarea, o None."""
        ultimo = None
        try:
            import numpy as np
            dummy = np.zeros(EMBEDDING_DIM, dtype=np.float32)
            results = self.bus.store.search(
                "agent_workspace_logs", dummy, top_k=1,
                filters={"task_id": task_id},
            )
            if results:
                ultimo = self.bus._deserialize_message(results[0])
                ultimo.pop("vector", None)
        except Exception as _exc:  # noqa: BLE001
            logger.warning("sandbox_loop: %s", _exc)
        return ultimo
