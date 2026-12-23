"""AdaptivePlanner core — clase principal ``AdaptivePlanner``.

Contiene el estado interno, seleccion de estrategia, registro de
feedback, recomendaciones, re-planificacion y estimacion de niveles.
Los metodos PSMAS viven en ``_PSMASMixin`` (psmas.py) y la
persistencia en ``_PersistenceMixin`` (persistence.py).

Extraccion mecanica del modulo original
``harness/orchestrator/adaptive_planner.py`` (sin cambios de logica
ni firmas).
"""

from __future__ import annotations

import hashlib
import logging
from typing import Any

from harness.failure_registry import (
    FailureRegistry,
    FailureType,
    Severity,
)
from harness.failure_registry import registry as _default_failure_registry
from harness.orchestrator.fanout_gate import SINGLE_AGENT_THRESHOLD

from .constants import (
    REPLAN_FAILURE_RATE,
    REPLAN_MIN_SUBTASKS,
)
from .models import PhasePlan, PlanFeedback, PlanStrategy, StrategyStats
from .persistence import _PersistenceMixin
from .psmas import _PSMASMixin

logger = logging.getLogger(__name__)


class AdaptivePlanner(_PSMASMixin, _PersistenceMixin):
    """
    Planificador adaptativo que aprende de ejecuciones anteriores.

    Incorpora PSMAS (Phase-Scheduled Multi-Agent Systems) para activación
    de agentes por fase angular, logrando ~27.3% de reducción de tokens.

    Uso:
        planner = AdaptivePlanner()

        # Decidir estrategia para una tarea
        strategy = planner.choose_strategy("implementar API REST con Docker")

        # Activar phase scheduling para 3+ agentes
        strategy = planner.choose_strategy(
            "investigar arquitectura",
            agents=["builder", "scientist", "guardian"],
        )
        phase_plan = planner.get_phase_plan()

        # Obtener agentes activos en una fase
        activos = planner.get_active_agents(
            ["builder", "scientist", "guardian"],
            phase_degrees=120.0,
        )

        # Comprimir contexto para agente inactivo
        resumen = planner.compress_context_for_idle(
            "guardian", context_largo, target_tokens=200,
        )

        # Registrar feedback después de ejecución
        planner.record_feedback(feedback)

        # Obtener recomendación
        rec = planner.get_recommendation("implementar API")
    """

    def __init__(
        self,
        storage_path: str | None = None,
        min_samples: int = 3,
        *,
        failure_registry: FailureRegistry | None = None,
    ) -> None:
        """Inicializa el planificador adaptativo, su estado y persistencia."""
        self._storage_path = storage_path or ""
        self._min_samples = min_samples
        self._failure_registry = (
            failure_registry
            if failure_registry is not None
            else _default_failure_registry
        )
        self._init_state()
        if self._storage_path:
            self._load()

    def _init_state(self) -> None:
        """Crea estadisticas, historial, estrategias conocidas y plan PSMAS."""
        self._strategy_stats: dict[str, StrategyStats] = {
            s.value: StrategyStats(strategy=s)
            for s in PlanStrategy
        }
        self._feedback_history: list[PlanFeedback] = []
        self._best_strategies: dict[str, tuple[PlanStrategy, float]] = {}
        self._phase_plan: PhasePlan = PhasePlan()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def _cached_strategy(
        self,
        task_hash: str,
        task_type: str,
        agents: list[str] | None,
    ) -> PlanStrategy | None:
        """Devuelve la estrategia cacheada con confianza > 0.7, si existe."""
        entry = self._best_strategies.get(task_hash)
        if entry is None or entry[1] <= 0.7:
            return None
        strategy, confidence = entry
        logger.info(
            "AdaptivePlanner: usando estrategia conocida %s "
            "(confianza=%.2f) para tarea tipo %s",
            strategy.value, confidence, task_type,
        )
        self._apply_phase_scheduling(strategy, agents, task_type)
        return strategy

    def choose_strategy(
        self,
        task: str,
        task_type: str | None = None,
        force_agent: str | None = None,
        known_strategy: PlanStrategy | None = None,
        agents: list[str] | None = None,
    ) -> PlanStrategy:
        """Elige la mejor estrategia de plan; activa PSMAS si hay 3+ agentes."""
        if known_strategy:
            return known_strategy
        if force_agent:
            return PlanStrategy.SINGLE_AGENT
        task_type_actual = task_type or self._detect_task_type(task)
        task_hash = self._hash_task(task)
        cached = self._cached_strategy(task_hash, task_type_actual, agents)
        if cached is not None:
            return cached
        strategy = self._select_by_task_type(task, task_type_actual)
        self._apply_phase_scheduling(strategy, agents, task_type_actual)
        logger.info(
            "AdaptivePlanner: estrategia %s para tarea tipo %s",
            strategy.value, task_type_actual,
        )
        return strategy

    def _remember_best_strategy(self, feedback: PlanFeedback) -> None:
        """Actualiza la mejor estrategia conocida para el tipo de tarea."""
        key = f"type:{feedback.task_type}"
        known = self._best_strategies.get(key)
        if known is None or feedback.success_rate > known[1]:
            self._best_strategies[key] = (feedback.strategy_used, feedback.success_rate)

    def record_feedback(self, feedback: PlanFeedback) -> None:
        """Registra feedback de una ejecucion y actualiza estadisticas."""
        stats = self._strategy_stats[feedback.strategy_used.value]
        stats.update(feedback)
        self._feedback_history.append(feedback)
        if len(self._feedback_history) > 100:
            self._feedback_history = self._feedback_history[-100:]
        self._remember_best_strategy(feedback)
        if self._storage_path:
            self._save()
        logger.info(
            "AdaptivePlanner: feedback registrado para %s | "
            "strategy=%s success_rate=%.2f",
            feedback.session_id, feedback.strategy_used.value, feedback.success_rate,
        )
        if feedback.success_rate < REPLAN_FAILURE_RATE:
            self._drain_failure_to_registry(feedback)

    def _failure_task(self, feedback: PlanFeedback) -> str:
        """Construye la descripcion de tarea del fallo drenado."""
        return f"AdaptivePlanner: success_rate bajo en task_type={feedback.task_type}"

    def _failure_error_msg(self, feedback: PlanFeedback) -> str:
        """Construye el mensaje de error del fallo drenado."""
        return (
            f"success_rate={feedback.success_rate:.2f} < "
            f"REPLAN_FAILURE_RATE={REPLAN_FAILURE_RATE} con estrategia "
            f"'{feedback.strategy_used.value}' | "
            f"session_id={feedback.session_id}"
        )

    def _failure_root_cause(self, feedback: PlanFeedback) -> str:
        """Construye la causa raiz legible del fallo drenado."""
        return (
            f"La estrategia '{feedback.strategy_used.value}' no alcanzo "
            f"la tasa de exito esperada para task_type "
            f"'{feedback.task_type}': success_rate="
            f"{feedback.success_rate:.2f}"
        )

    def _log_drain_error(self, exc: OSError) -> None:
        """Registra el warning de un drenado best-effort fallido."""
        logger.warning(
            "WHAT=no se pudo persistir el fallo del planner en "
            "FailureRegistry WHY=%s WHERE=AdaptivePlanner."
            "_drain_failure_to_registry (el feedback del planner se "
            "registro igual; el drain es best-effort)",
            exc,
        )

    def _drain_failure_to_registry(self, feedback: PlanFeedback) -> None:
        """Drena un feedback fallido al FailureRegistry central (best-effort)."""
        try:
            self._failure_registry.record(
                task=self._failure_task(feedback),
                failure_type=FailureType.RUNTIME,
                error_msg=self._failure_error_msg(feedback),
                root_cause=self._failure_root_cause(feedback),
                resolution="pending",
                severity=Severity.HIGH,
                function_name="AdaptivePlanner.record_feedback",
                tags=(feedback.task_type, feedback.strategy_used.value),
            )
        except OSError as exc:
            self._log_drain_error(exc)

    def get_recommendation(self, task: str) -> dict[str, Any]:
        """Obtiene recomendacion completa para una tarea."""
        task_type = self._detect_task_type(task)
        self._hash_task(task)
        strategy = self.choose_strategy(task, task_type)
        stats = self._strategy_stats[strategy.value]
        known = self._best_strategies.get(f"type:{task_type}")
        recommendation: dict[str, Any] = {
            "task_type": task_type,
            "recommended_strategy": strategy.value,
            "confidence": known[1] if known else stats.avg_success_rate,
            "strategy_stats": stats.to_dict(),
            "total_feedback_samples": len(self._feedback_history),
            "alternative_strategies": {
                k: v.to_dict()
                for k, v in self._strategy_stats.items()
                if k != strategy.value and v.total_uses > 0
            },
        }
        phase_plan = self.get_phase_plan()
        if phase_plan.get("agent_phases"):
            recommendation["phase_plan"] = phase_plan
        return recommendation

    def should_replan(
        self,
        feedback: PlanFeedback,
        healing_context: dict[str, Any] | None = None,
    ) -> tuple[bool, str | None]:
        """Determina si se debe re-planificar basado en feedback."""
        if feedback.success_rate < REPLAN_FAILURE_RATE and feedback.subtask_count > REPLAN_MIN_SUBTASKS:
            return True, f"failure_rate={feedback.success_rate:.2f} (umbral={REPLAN_FAILURE_RATE})"
        if healing_context:
            stalled_warnings = healing_context.get("stalled_warnings", 0)
            if stalled_warnings >= 2:
                return True, f"{stalled_warnings} stall warnings consecutivos"
        recent = self._feedback_history[-5:] if len(self._feedback_history) >= 5 else self._feedback_history
        consecutivo_failures = sum(1 for f in recent if f.success_rate < REPLAN_FAILURE_RATE)
        if len(recent) >= 3 and consecutivo_failures >= 2:
            return True, f"{consecutivo_failures}/{len(recent)} ejecuciones recientes fallaron"
        return False, None

    def estimate_levels(self, task: str, strategy: PlanStrategy) -> int:
        """
        Estima el número óptimo de niveles para una tarea.

        Args:
            task: Mensaje de la tarea.
            strategy: Estrategia elegida.

        Returns:
            Número de niveles recomendados.
        """
        if strategy == PlanStrategy.SINGLE_AGENT:
            return 1
        elif strategy == PlanStrategy.SEQUENTIAL:
            # Estimar basado en complejidad del texto
            word_count = len(task.split())
            if word_count < 10:
                return 1
            elif word_count < 30:
                return 2
            elif word_count < 60:
                return 3
            else:
                return 4
        elif strategy == PlanStrategy.FAN_OUT_FAN_IN:
            return 2  # fan-out → fan-in
        else:  # HYBRID
            return 3

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _detect_task_type(self, task: str) -> str:
        """Detecta el tipo de tarea del mensaje."""
        if not task:
            return "unknown"

        msg_lower = task.lower()

        # Mapping de keywords a tipos
        type_keywords = {
            "deploy": ["deploy", "desplegar", "deployment", "release"],
            "implement": ["implement", "implementar", "create", "crear", "build", "construir"],
            "research": ["research", "investigar", "study", "analizar", "analyze"],
            "test": ["test", "testing", "probar", "validar", "validate"],
            "refactor": ["refactor", "refactorizar", "optimizar", "optimize"],
            "document": ["document", "documentar", "docs", "readme"],
            "design": ["design", "diseñar", "architecture", "arquitectura"],
            "fix": ["fix", "bug", "arreglar", "reparar", "error", "issue"],
        }

        for ttype, keywords in type_keywords.items():
            if any(kw in msg_lower for kw in keywords):
                return ttype

        return "general"

    def _hash_task(self, task: str) -> str:
        """Hash del mensaje para identificar tareas similares."""
        # Normalizar: lowercase, strip, sort words
        words = sorted(task.lower().strip().split())
        normalized = " ".join(words)
        return hashlib.md5(normalized.encode(), usedforsecurity=False).hexdigest()[:12]

    def _degrade_if_strong(self, strategy: PlanStrategy) -> PlanStrategy:
        """Gate anti-sobre-descomposicion (ADR-0075, arXiv:2602.07787).

        Args:
            strategy: Estrategia seleccionada.

        Returns:
            SINGLE_AGENT si el baseline single-agent tiene evidencia
            (>= min_samples) con success rate >= umbral (el multi solo
            anade ruido x17.2); la estrategia original en cualquier otro
            caso (incluido cuando single no tiene datos: no hay baseline).
        """
        single_stats = self._strategy_stats[PlanStrategy.SINGLE_AGENT.value]
        if (
            strategy is not PlanStrategy.SINGLE_AGENT
            and single_stats.total_uses >= self._min_samples
            and single_stats.avg_success_rate >= SINGLE_AGENT_THRESHOLD
        ):
            logger.info(
                "adaptive_planner: baseline single-agent %.2f >= %.2f (%d usos); "
                "degradando %s a SINGLE_AGENT (anti-sobre-descomposicion)",
                single_stats.avg_success_rate, SINGLE_AGENT_THRESHOLD,
                single_stats.total_uses, strategy.value,
            )
            return PlanStrategy.SINGLE_AGENT
        return strategy

    def _heuristic_strategy(self, task_type: str) -> PlanStrategy:
        """Devuelve la estrategia heuristica por tipo de tarea."""
        type_strategy = {
            "deploy": PlanStrategy.SEQUENTIAL,
            "implement": PlanStrategy.HYBRID,
            "research": PlanStrategy.SINGLE_AGENT,
            "test": PlanStrategy.SEQUENTIAL,
            "refactor": PlanStrategy.SEQUENTIAL,
            "document": PlanStrategy.SINGLE_AGENT,
            "design": PlanStrategy.HYBRID,
            "fix": PlanStrategy.SINGLE_AGENT,
            "general": PlanStrategy.HYBRID,
        }
        return type_strategy.get(task_type, PlanStrategy.HYBRID)

    def _best_historical_strategy(self, base_strategy: PlanStrategy) -> PlanStrategy:
        """Elige la estrategia con mejor tasa historica sobre la base."""
        stats = self._strategy_stats[base_strategy.value]
        if stats.total_uses < self._min_samples:
            return base_strategy
        best_strategy = base_strategy
        best_rate = stats.avg_success_rate
        for s_stats in self._strategy_stats.values():
            if s_stats.total_uses >= self._min_samples and s_stats.avg_success_rate > best_rate:
                best_rate = s_stats.avg_success_rate
                best_strategy = s_stats.strategy
        return best_strategy

    def _select_by_task_type(self, task: str, task_type: str) -> PlanStrategy:
        """Selecciona estrategia basada en tipo de tarea."""
        key = f"type:{task_type}"
        if key in self._best_strategies:
            return self._degrade_if_strong(self._best_strategies[key][0])
        base_strategy = self._heuristic_strategy(task_type)
        return self._degrade_if_strong(self._best_historical_strategy(base_strategy))
