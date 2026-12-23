"""Planificacion y aprendizaje online de MARSScheduler.

Submodulo interno del paquete :mod:`harness.orchestrator.mars_scheduler`.

Define ``_MARSSchedulingMixin`` con ``schedule_task``, ``record_outcome``,
``dispatch_queued`` y ``_dispatch_queued``, extraidos de forma mecanica
desde ``mars_scheduler.py`` (regla AGR: archivos < 500 lineas). Los cuerpos
son identicos al original; las llamadas a helpers privados (``_compute_*``,
``_get_q_value``, etc.) se resuelven via delegadores definidos en
:mod:`harness.orchestrator.mars_scheduler.core`.
"""

from __future__ import annotations

import heapq
import logging
import random
import time
from typing import TYPE_CHECKING

from harness.failure_registry import (
    FailureType,
    Severity,
)
from harness.orchestrator.mars_scheduler_types import (
    CONGESTION_THRESHOLD,
    AgentProfile,
    Assignment,
    TaskSpec,
)

from .state_mixin import _MARSStateMixin

logger = logging.getLogger(__name__)


class _MARSSchedulingMixin(_MARSStateMixin):
    """Planificacion, aprendizaje Q y despacho de cola de MARSScheduler."""

    if TYPE_CHECKING:
        def _compute_match_score(self, profile: AgentProfile, task: TaskSpec) -> float:
            """Calcula el score de afinidad agente-tarea (declaracion)."""
            ...

        def _compute_effective_priority(self, task: TaskSpec) -> float:
            """Calcula la prioridad efectiva de la tarea (declaracion)."""
            ...

    def _validate_schedule_task(self, task: TaskSpec) -> None:
        """Valida task_id no vacio y value no negativo."""
        if not task.task_id or not task.task_id.strip():
            raise ValueError(
                f"WHAT: task.task_id='{task.task_id}' esta vacio. "
                f"WHY: Toda tarea necesita un identificador valido. "
                f"WHERE: MARSScheduler.schedule_task"
            )
        if task.value < 0:
            raise ValueError(
                f"WHAT: task.value={task.value} < 0. "
                f"WHY: El valor de una tarea no puede ser negativo. "
                f"WHERE: MARSScheduler.schedule_task"
            )

    def _ensure_agents_registered(self) -> None:
        """Lanza RuntimeError si no hay agentes registrados."""
        if not self._agents:
            raise RuntimeError(
                "WHAT: No hay agentes registrados en MARSScheduler. "
                "WHY: No se pueden planificar tareas sin agentes. "
                "WHERE: MARSScheduler.schedule_task. "
                "SUGGEST: Registrar al menos un agente con register_agent()."
            )

    def _build_assignment(
        self,
        task: TaskSpec,
        agent_id: str,
        match_score: float,
        profile: AgentProfile,
    ) -> Assignment:
        """Construye la Assignment con outcomes esperados del agente."""
        expected_success, expected_cost, expected_latency = (
            self._estimate_outcomes(profile, task, match_score)
        )
        return Assignment(
            task_id=task.task_id,
            agent_id=agent_id,
            match_score=match_score,
            expected_success=expected_success,
            expected_cost=expected_cost,
            expected_latency=expected_latency,
        )

    def _evaluate_agents_for_task(self, task: TaskSpec) -> tuple[Assignment | None, float]:
        """Evalua agentes habilitados y retorna la mejor asignacion y score."""
        best_assignment: Assignment | None = None
        best_score = float("-inf")
        for agent_id, profile in self._agents.items():
            if not profile.enabled or profile.current_load >= profile.max_load:
                continue
            match_score = self._compute_match_score(profile, task)
            if match_score < self._min_match_threshold:
                continue
            q_value = self._get_q_value(agent_id, task.task_type)
            if random.random() < self._exploration_rate:
                q_value += random.gauss(0, 0.1)
            net_benefit = self._compute_net_benefit(match_score, q_value, task)
            if net_benefit > best_score:
                best_score = net_benefit
                best_assignment = self._build_assignment(
                    task, agent_id, match_score, profile
                )
        return best_assignment, best_score

    def _assign_best_task(
        self, task: TaskSpec, assignment: Assignment, best_score: float
    ) -> None:
        """Marca la asignacion ganadora en ejecucion y actualiza contadores."""
        profile = self._agents[assignment.agent_id]
        profile.current_load += 1
        profile.total_tasks += 1
        profile.last_assigned = time.time()
        self._running_tasks[task.task_id] = (assignment.agent_id, time.time())
        self._running_specs[task.task_id] = task
        self._total_scheduled += 1
        logger.info(
            "MARSScheduler: tarea '%s' asignada a '%s' "
            "(match=%.3f, benefit=%.3f)",
            task.task_id, assignment.agent_id,
            assignment.match_score, best_score,
        )

    def _enqueue_task(self, task: TaskSpec) -> None:
        """Encola una tarea por prioridad efectiva respetando max_queue."""
        effective_priority = self._compute_effective_priority(task)
        heapq.heappush(self._task_queue, (-effective_priority, time.time(), task))
        while len(self._task_queue) > self._max_queue:
            removed = heapq.heappop(self._task_queue)
            logger.warning(
                "MARSScheduler: cola llena, tarea '%s' descartada",
                removed[2].task_id,
            )
        logger.info(
            "MARSScheduler: tarea '%s' encolada (prioridad=%.3f, "
            "cola_size=%d)",
            task.task_id, effective_priority, len(self._task_queue),
        )

    def schedule_task(
        self,
        task: TaskSpec,
    ) -> Assignment | None:
        """Planifica una tarea asignandola al mejor agente disponible.

        Valida la tarea, evalua agentes habilitados con carga disponible,
        asigna o encola, y decae la tasa de exploracion.
        """
        self._validate_schedule_task(task)
        with self._lock:
            self._ensure_agents_registered()
            if task.task_id in self._running_tasks:
                logger.warning(
                    "MARSScheduler: tarea '%s' ya esta en ejecucion",
                    task.task_id,
                )
                return None
            best_assignment, best_score = self._evaluate_agents_for_task(task)
            if best_assignment is not None:
                self._assign_best_task(task, best_assignment, best_score)
            else:
                self._enqueue_task(task)
            self._exploration_rate *= self._exploration_decay
            self._steps += 1
            return best_assignment

    def _validate_outcome_metrics(self, latency: float, cost: float) -> None:
        """Valida que latencia y costo no sean negativos."""
        if latency < 0:
            raise ValueError(
                f"WHAT: latency={latency} < 0. "
                f"WHY: La latencia no puede ser negativa. "
                f"WHERE: MARSScheduler.record_outcome"
            )
        if cost < 0:
            raise ValueError(
                f"WHAT: cost={cost} < 0. "
                f"WHY: El costo no puede ser negativo. "
                f"WHERE: MARSScheduler.record_outcome"
            )

    def _validate_running_agent(self, task_id: str, agent_id: str) -> None:
        """Valida que la tarea este en ejecucion y el agente coincida."""
        running_entry = self._running_tasks.get(task_id)
        if running_entry is None:
            raise ValueError(
                f"WHAT: task_id='{task_id}' no encontrada en ejecucion. "
                f"WHY: Solo se pueden registrar outcomes de tareas "
                f"planificadas. "
                f"WHERE: MARSScheduler.record_outcome. "
                f"RUNNING: {list(self._running_tasks.keys())}"
            )
        expected_agent, _start_time = running_entry
        if agent_id != expected_agent:
            raise ValueError(
                f"WHAT: agent_id='{agent_id}' no coincide con el "
                f"asignado '{expected_agent}' para tarea '{task_id}'. "
                f"WHY: El outcome debe venir del agente asignado. "
                f"WHERE: MARSScheduler.record_outcome"
            )

    def _get_agent_profile(self, agent_id: str) -> AgentProfile:
        """Obtiene el perfil registrado del agente o lanza ValueError."""
        profile = self._agents.get(agent_id)
        if profile is None:
            raise ValueError(
                f"WHAT: agent_id='{agent_id}' no registrado. "
                f"WHY: El agente debe estar registrado. "
                f"WHERE: MARSScheduler.record_outcome"
            )
        return profile

    def _apply_outcome_to_profile(
        self,
        profile: AgentProfile,
        success: bool,
        latency: float,
        cost: float,
    ) -> None:
        """Actualiza contadores y carga del perfil del agente."""
        profile.current_load = max(0, profile.current_load - 1)
        if success:
            profile.successes += 1
        else:
            profile.failures += 1
        profile.total_latency += latency
        profile.total_cost += cost

    def _update_q_model(
        self,
        agent_id: str,
        task_id: str,
        success: bool,
        latency: float,
        cost: float,
    ) -> tuple[float, float]:
        """Actualiza la tabla Q y retorna (reward, q_value_actualizado)."""
        reward = self._compute_q_reward(success, latency, cost)
        max_future_q = self._get_max_q_for_task(agent_id)
        current_q = self._get_q_value(agent_id, task_id)
        updated_q = current_q + self._learning_rate * (
            reward + self._discount_factor * max_future_q - current_q
        )
        self._q_table[agent_id, task_id] = updated_q
        return reward, updated_q

    def _append_completed_task(
        self,
        task_id: str,
        agent_id: str,
        success: bool,
        latency: float,
        cost: float,
        reward: float,
        updated_q: float,
    ) -> None:
        """Registra la tarea en el historial y actualiza totales."""
        self._completed_tasks.append({
            "task_id": task_id,
            "agent_id": agent_id,
            "success": success,
            "latency": latency,
            "cost": cost,
            "reward": round(reward, 4),
            "q_value_updated": round(updated_q, 4),
            "timestamp": time.time(),
        })
        if success:
            self._total_completed += 1
        else:
            self._total_failures += 1
        max_history = max(500, len(self._agents) * 100)
        if len(self._completed_tasks) > max_history:
            self._completed_tasks = self._completed_tasks[-max_history:]

    def _log_and_dispatch_outcome(
        self,
        task_id: str,
        agent_id: str,
        success: bool,
        latency: float,
        cost: float,
        reward: float,
        updated_q: float,
        spec: TaskSpec | None,
    ) -> None:
        """Loguea el outcome, drena fallo si aplica y despacha la cola."""
        logger.debug(
            "MARSScheduler: tarea '%s' completada por '%s' "
            "(success=%s, latency=%.2fs, cost=%.0f, reward=%.4f, q=%.4f)",
            task_id, agent_id, success, latency, cost, reward, updated_q,
        )
        if not success:
            self._drain_task_failure_to_registry(
                task_id, agent_id, latency, cost, spec,
            )
        self._dispatch_queued()

    def record_outcome(
        self,
        task_id: str,
        agent_id: str,
        success: bool,
        latency: float,
        cost: float,
    ) -> None:
        """Registra el resultado de una tarea y actualiza el modelo Q."""
        self._validate_outcome_metrics(latency, cost)
        with self._lock:
            self._validate_running_agent(task_id, agent_id)
            profile = self._get_agent_profile(agent_id)
            self._apply_outcome_to_profile(profile, success, latency, cost)
            reward, updated_q = self._update_q_model(
                agent_id, task_id, success, latency, cost
            )
            del self._running_tasks[task_id]
            spec = self._running_specs.pop(task_id, None)
            self._append_completed_task(
                task_id, agent_id, success, latency, cost, reward, updated_q,
            )
        self._log_and_dispatch_outcome(
            task_id, agent_id, success, latency, cost, reward, updated_q, spec,
        )

    def _drain_task_failure_to_registry(
        self, task_id: str, agent_id: str, latency: float,
        cost: float, spec: TaskSpec | None,
    ) -> None:
        """Drena una tarea fallida al FailureRegistry central (best-effort).

        Persiste un ``FailureRecord`` cuando una tarea termina con
        ``success=False`` para la destilacion de fallos (SESA). Si el
        registry lanza ``OSError`` se loguea warning y NO se propaga.

        Args:
            task_id: ID de la tarea fallida.
            agent_id: Agente que la ejecuto.
            latency: Latencia real en segundos.
            cost: Costo real en tokens.
            spec: TaskSpec original (o None) para descripcion y task_type.
        """
        try:
            self._record_task_failure(task_id, agent_id, latency, cost, spec)
        except OSError as exc:
            logger.warning(
                "WHAT=no se pudo persistir el fallo de MARS en "
                "FailureRegistry WHY=%s WHERE=MARSScheduler."
                "_drain_task_failure_to_registry (el outcome se registro "
                "igual; el drain es best-effort)",
                exc,
            )

    def _record_task_failure(
        self, task_id: str, agent_id: str, latency: float,
        cost: float, spec: TaskSpec | None,
    ) -> None:
        """Construye y persiste el FailureRecord de una tarea fallida."""
        task_type = spec.task_type if spec is not None else "unknown"
        description = (
            spec.description
            if spec is not None and spec.description
            else f"MARS task '{task_id}' (type={task_type})"
        )
        self._failure_registry.record(
            task=description,
            failure_type=FailureType.RUNTIME,
            error_msg=(
                f"Tarea '{task_id}' fallo con agent_id='{agent_id}': "
                f"latency={latency:.2f}s, cost={cost:.0f} tokens"
            ),
            root_cause=(
                f"El agente '{agent_id}' no completo la tarea '{task_id}' "
                f"(task_type='{task_type}'); latency={latency:.2f}s, "
                f"cost={cost:.0f}"
            ),
            resolution="pending",
            severity=Severity.MEDIUM,
            function_name="MARSScheduler.record_outcome",
            tags=("mars", agent_id, task_type),
        )

    def dispatch_queued(self) -> int:
        """Intenta despachar tareas de la cola a agentes disponibles.

        WHAT: Revisa la cola de prioridad y asigna tareas a agentes
        que tengan capacidad disponible.
        WHY: Las tareas se encolan cuando no hay agentes disponibles;
        al liberarse capacidad, deben reasignarse automaticamente.
        WHERE: Llamado despues de cada outcome, o manualmente para
        forzar re-planificacion.

        Returns:
            Numero de tareas despachadas desde la cola.
        """
        return self._dispatch_queued()

    def _dispatch_queued(self) -> int:
        """Implementacion interna de despacho de cola."""
        dispatched = 0
        with self._lock:
            # Reconstruir heap de tareas encolables
            remaining_queue: list[tuple[float, float, TaskSpec]] = []
            while self._task_queue:
                _neg_priority, _timestamp, task = heapq.heappop(self._task_queue)
                # Verificar deadline
                if task.deadline and time.time() > task.deadline:
                    logger.warning(
                        "MARSScheduler: tarea '%s' expiro (deadline superado)",
                        task.task_id,
                    )
                    continue
                # Buscar agente disponible para esta tarea
                available = self._find_available_agent(task)
                if available is not None:
                    agent_id, match_score = available
                    self._assign_queued_task(task, agent_id, match_score)
                    dispatched += 1
                else:
                    self._requeue_task(remaining_queue, task)
            self._task_queue = remaining_queue
            self._warn_if_congested()
        return dispatched

    def _find_available_agent(self, task: TaskSpec) -> tuple[str, float] | None:
        """Busca un agente habilitado con capacidad y match suficiente.

        Returns:
            Tupla (agent_id, match_score) o None si no hay agente apto.
        """
        for agent_id, profile in self._agents.items():
            if not profile.enabled:
                continue
            if profile.current_load >= profile.max_load:
                continue
            match_score = self._compute_match_score(profile, task)
            if match_score < self._min_match_threshold:
                continue
            return agent_id, match_score
        return None

    def _assign_queued_task(
        self, task: TaskSpec, agent_id: str, match_score: float,
    ) -> None:
        """Asigna una tarea encolada al agente y actualiza contadores."""
        profile = self._agents[agent_id]
        profile.current_load += 1
        profile.total_tasks += 1
        profile.last_assigned = time.time()
        self._running_tasks[task.task_id] = (agent_id, time.time())
        self._running_specs[task.task_id] = task
        self._total_scheduled += 1
        logger.info(
            "MARSScheduler: tarea encolada '%s' despachada a '%s' "
            "(match=%.3f)",
            task.task_id, agent_id, match_score,
        )

    def _requeue_task(
        self, remaining_queue: list[tuple[float, float, TaskSpec]],
        task: TaskSpec,
    ) -> None:
        """Re-encola una tarea sin agente con prioridad actualizada."""
        effective_priority = self._compute_effective_priority(task)
        heapq.heappush(remaining_queue, (
            -effective_priority,
            time.time(),
            task,
        ))

    def _warn_if_congested(self) -> None:
        """Emite warning de congestion si la carga supera el umbral (rate-limit)."""
        total_capacity = sum(
            a.max_load for a in self._agents.values()
        )
        total_load = sum(
            a.current_load for a in self._agents.values()
        )
        if total_capacity > 0:
            load_ratio = total_load / total_capacity
            if load_ratio > CONGESTION_THRESHOLD:
                now = time.time()
                if now - self._last_congestion_warn > 30.0:
                    logger.warning(
                        "MARSScheduler: CONGESTION detectada "
                        "(load=%.1f%%, queue=%d, running=%d)",
                        load_ratio * 100,
                        len(self._task_queue),
                        len(self._running_tasks),
                    )
                    self._last_congestion_warn = now
