"""
TokenUsageTracker — Medicion de tokens por agente/llamada (ADR-0041 H2).

WHAT: Registra el uso real de tokens (input/output/cache) por agente y
llamada, agrega resumenes por agente, detecta fugas de tokens via alertas
respecto al presupuesto (SSOT token_budgets.yaml) y exporta un snapshot
serializable para telemetria/dashboard.
WHY: Hallazgo Anthropic 2026 — en agentes, el token usage explica ~80% de
la varianza de rendimiento. "Mide y controla tokens por agente primero".
WHERE: Complementa ``TokenBudget`` (presupuesto asignado) con la MEDICION
del uso real; puede alimentar spans ``gen_ai.usage.*`` de
``harness.observability.opentelemetry_agent``.

Uso:
    tracker = TokenUsageTracker()
    tracker.record_from_provider("builder", "gpt-x", {
        "prompt_tokens": 100, "completion_tokens": 20, "cached_tokens": 30,
    })
    alerts = tracker.alerts({"builder": 3072})
"""

from __future__ import annotations

import logging
import threading
import time  # noqa: F401
from collections import deque
from dataclasses import dataclass, field  # noqa: F401
from types import MappingProxyType  # noqa: F401
from typing import Any

from .token_usage_types import (
    _PROVIDER_KEY_MAP,
    ALERT_THRESHOLD,
    CACHE_HEALTH_MIN_INPUT,
    CACHE_HEALTH_MIN_RATIO,
    MAX_RECORDS,
    AgentUsageSummary,
    CacheHealth,
    ModelEfficiencyEntry,
    UsageRecord,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Tracker principal
# ---------------------------------------------------------------------------


class TokenUsageTracker:
    """Medidor de tokens por agente con agregacion, alertas y export.

    WHAT: Guarda registros en un buffer circular thread-safe, agrega por
    agente y emite alertas cuando un agente supera el umbral de su budget.
    WHY: Sin medicion real no se puede controlar el gasto; los budgets
    (``TokenBudget``) definen el limite, este tracker mide lo consumido.
    WHERE: Runtime de orquestacion — despues de cada llamada LLM.

    Uso:
        tracker = TokenUsageTracker()
        tracker.record(UsageRecord("builder", "gpt-x", 100, 20))
        summary = tracker.usage_by_agent()["builder"]
        for alert in tracker.alerts({"builder": 3072}):
            logger.warning(alert)
    """

    def __init__(self, max_records: int = MAX_RECORDS) -> None:
        """Inicializa el tracker con un buffer circular.

        Args:
            max_records: Maximo de registros retenidos; al superarlo se
                descartan los mas antiguos (deque circular).

        Raises:
            ValueError: Si ``max_records`` < 1.
        """
        if max_records < 1:
            raise ValueError(
                f"WHAT: max_records={max_records} debe ser >= 1. "
                f"WHY: el buffer circular necesita al menos 1 slot. "
                f"WHERE: TokenUsageTracker.__init__"
            )
        self._max_records = max_records
        self._records: deque[UsageRecord] = deque(maxlen=max_records)
        self._lock = threading.RLock()

    def record(self, usage: UsageRecord) -> None:
        """Registra una llamada LLM; descarta la mas antigua si se excede max_records.

        Args:
            usage: Registro de uso de tokens a almacenar.
        """
        with self._lock:
            self._records.append(usage)

    def record_from_provider(self, agent: str, model: str, provider_usage: dict[str, int]) -> None:
        """Registra uso directamente desde un dict de usage del provider.

        Mapea claves comunes del proveedor a ``UsageRecord``; las claves
        desconocidas se ignoran.

        Args:
            agent: Identificador del agente.
            model: Modelo LLM usado.
            provider_usage: Dict de usage con claves del proveedor.

        Raises:
            ValueError: Si ``agent`` esta vacio.
        """
        mapped: dict[str, int] = {}
        for provider_key, target in _PROVIDER_KEY_MAP.items():
            value = provider_usage.get(provider_key)
            if value is not None:
                mapped[target] = mapped.get(target, 0) + int(value)
        usage = UsageRecord(
            agent=agent,
            model=model,
            input_tokens=mapped.get("input_tokens", 0),
            output_tokens=mapped.get("output_tokens", 0),
            cache_read_tokens=mapped.get("cache_read_tokens", 0),
            cache_write_tokens=mapped.get("cache_write_tokens", 0),
        )
        self.record(usage)

    def usage_by_agent(self) -> dict[str, AgentUsageSummary]:
        """Agrega el uso de tokens por agente.

        Returns:
            Dict {agente: AgentUsageSummary} con calls, totales y cache hits.
        """
        with self._lock:
            grouped: dict[str, list[UsageRecord]] = {}
            for rec in self._records:
                grouped.setdefault(rec.agent, []).append(rec)
            return {
                agent: self._aggregate(agent, records)
                for agent, records in grouped.items()
            }

    def total_tokens(self) -> int:
        """Total global de tokens consumidos (todos los registros)."""
        with self._lock:
            return sum(rec.total() for rec in self._records)

    def top_consumers(self, n: int = 5) -> tuple[AgentUsageSummary, ...]:
        """Retorna los top N agentes por total de tokens (descendente).

        Args:
            n: Cantidad maxima de resultados.

        Returns:
            Tuple de ``AgentUsageSummary`` ordenada por total_tokens desc.
        """
        ordered = sorted(
            self.usage_by_agent().values(),
            key=lambda s: s.total_tokens,
            reverse=True,
        )
        return tuple(ordered[:n])

    def cache_hit_ratio(self, agent: str | None = None) -> float:
        """Ratio de cache: cache_read / (input + cache_read) en [0, 1].

        Args:
            agent: Si se especifica, limita al calculo del agente; si es
                None, calcula el ratio global.

        Returns:
            Ratio en [0.0, 1.0]; 0.0 si no hay datos o denominador 0.
        """
        with self._lock:
            records = (
                self._records
                if agent is None
                else [rec for rec in self._records if rec.agent == agent]
            )
            cache_read = sum(rec.cache_read_tokens for rec in records)
            input_tokens = sum(rec.input_tokens for rec in records)
            denominator = input_tokens + cache_read
            if denominator <= 0:
                return 0.0
            return min(1.0, max(0.0, cache_read / denominator))

    def cache_health(
        self, min_input_tokens: int = CACHE_HEALTH_MIN_INPUT
    ) -> tuple[CacheHealth, ...]:
        """Diagnostica la salud de cache de prompt por agente.

        Args:
            min_input_tokens: Volumen minimo para diagnosticar.

        Returns:
            Tuple de CacheHealth (uno por agente con registros).
        """
        with self._lock:
            grouped = self._group_records_by_agent()
            return tuple(
                self._health_for_agent(agent, records, min_input_tokens)
                for agent, records in grouped.items()
            )

    def _group_records_by_agent(self) -> dict[str, list[UsageRecord]]:
        """Agrupa los registros del buffer por agente.

        Returns:
            Dict {agente: lista de registros}.
        """
        grouped: dict[str, list[UsageRecord]] = {}
        for rec in self._records:
            grouped.setdefault(rec.agent, []).append(rec)
        return grouped

    @staticmethod
    def _health_for_agent(
        agent: str, records: list[UsageRecord], min_input_tokens: int,
    ) -> CacheHealth:
        """Construye el diagnostico de salud de cache de un agente.

        Args:
            agent: Nombre del agente.
            records: Registros del agente.
            min_input_tokens: Volumen minimo para diagnosticar.

        Returns:
            CacheHealth del agente.
        """
        cache_read = sum(r.cache_read_tokens for r in records)
        input_tokens = sum(r.input_tokens for r in records)
        total = input_tokens + cache_read
        ratio = min(1.0, max(0.0, cache_read / total)) if total > 0 else 0.0
        needs = total >= min_input_tokens and ratio < CACHE_HEALTH_MIN_RATIO
        reason = TokenUsageTracker._cache_health_reason(
            ratio, total, needs, min_input_tokens,
        )
        return CacheHealth(
            agent=agent, hit_ratio=ratio, total_input=total,
            cache_read=cache_read, needs_attention=needs, reason=reason,
        )

    @staticmethod
    def _cache_health_reason(
        ratio: float, total: int, needs: bool, min_input_tokens: int,
    ) -> str:
        """Genera el texto de diagnostico de salud de cache.

        Args:
            ratio: Ratio de cache observado.
            total: Volumen total de input medido.
            needs: Si requiere atencion por cache-buster.
            min_input_tokens: Volumen minimo para diagnosticar.

        Returns:
            Mensaje de diagnostico legible.
        """
        if needs:
            return (
                f"hit_ratio={ratio:.2f} < {CACHE_HEALTH_MIN_RATIO:.2f} con "
                f"volumen={total}: probable cache-buster (timestamps en "
                f"system, few-shots reordenados o tool list dinamica)."
            )
        if total < min_input_tokens:
            return f"volumen insuficiente ({total} < {min_input_tokens})."
        return f"hit_ratio={ratio:.2f} saludable."

    def pressure(self, budget_tokens: int) -> float:
        """Presion de contexto: tokens usados / presupuesto (determinista).

        WHAT: Proyeccion de presion sin llamadas LLM (deepseek-harness:
            token-meter determinista).
        WHY: Decidir prune/summarize/evict ANTES del overflow, no despues.
        WHERE: Monitoreo del pipeline de contexto junto a cache_health.

        Args:
            budget_tokens: Presupuesto total de tokens (> 0).

        Returns:
            Ratio en [0.0, +inf) (puede exceder 1.0 = overflow).

        Raises:
            ValueError: Si budget_tokens <= 0 (WHAT+WHY+WHERE).
        """
        if budget_tokens <= 0:
            raise ValueError(
                f"WHAT: budget_tokens invalido: {budget_tokens}. "
                "WHY: la presion divide por el presupuesto; debe ser > 0. "
                "WHERE: TokenUsageTracker.pressure"
            )
        with self._lock:
            used = sum(r.total() for r in self._records)
        return used / budget_tokens

    def model_efficiency_report(self) -> tuple[ModelEfficiencyEntry, ...]:
        """Eficiencia por modelo: tokens promedio por llamada (desc).

        WHAT: Agrupa los registros por modelo y calcula tokens/llamada.
        WHY: Frontera (Copilot 2026) — hasta 40% de variacion de tokens
        entre modelos con el mismo harness; la metrica permite re-ponderar
        el complexity/cascade routing por eficiencia real.
        WHERE: Monitoreo periodico junto a ``cache_health``.

        Returns:
            Tuple de ModelEfficiencyEntry ordenado por avg_total_tokens desc.
        """
        with self._lock:
            grouped: dict[str, list[UsageRecord]] = {}
            for rec in self._records:
                grouped.setdefault(rec.model, []).append(rec)
            entries: list[ModelEfficiencyEntry] = []
            for model, records in grouped.items():
                totals = [r.total() for r in records]
                entries.append(ModelEfficiencyEntry(
                    model=model,
                    calls=len(records),
                    avg_total_tokens=sum(totals) / len(totals) if totals else 0.0,
                ))
            entries.sort(key=lambda e: (-e.avg_total_tokens, e.model))
            return tuple(entries)

    def alerts(self, budgets: dict[str, int]) -> tuple[str, ...]:
        """Genera alertas para agentes que superan el umbral de su budget.

        Args:
            budgets: Dict {agente: presupuesto en tokens}.

        Returns:
            Tuple de mensajes de alerta; vacio si no hay agentes sobre el umbral.
        """
        summaries = self.usage_by_agent()
        messages = [
            self._alert_message(agent, summary, budget)
            for agent, budget in budgets.items()
            if (summary := summaries.get(agent)) is not None
            and summary.total_tokens > int(budget * ALERT_THRESHOLD)
        ]
        return tuple(messages)

    @staticmethod
    def _alert_message(
        agent: str, summary: AgentUsageSummary, budget: int,
    ) -> str:
        """Construye el mensaje WHAT+WHY+WHERE de una alerta de consumo.

        Args:
            agent: Agente que excedio el umbral.
            summary: Resumen agregado del agente.
            budget: Presupuesto asignado en tokens.

        Returns:
            Mensaje legible de alerta.
        """
        pct = (summary.total_tokens / budget * 100) if budget else 100.0
        return (
            f"WHAT: agente '{agent}' excedio {ALERT_THRESHOLD:.0%} de su "
            f"presupuesto (uso={summary.total_tokens}/{budget} = {pct:.1f}%). "
            "WHY: deteccion temprana de fugas de tokens por agente. "
            "WHERE: TokenUsageTracker.alerts"
        )

    def export(self) -> dict[str, Any]:
        """Snapshot serializable para telemetria/dashboard.

        Returns:
            Dict plano con max_records, record_count, total_tokens y agentes
            agregados (JSON-serializable).
        """
        with self._lock:
            return {
                "max_records": self._max_records,
                "record_count": len(self._records),
                "total_tokens": self.total_tokens(),
                "agents": {
                    agent: {
                        "calls": summary.calls,
                        "total_tokens": summary.total_tokens,
                        "input_tokens": summary.input_tokens,
                        "output_tokens": summary.output_tokens,
                        "cache_hits": summary.cache_hits,
                        "est_inferred": summary.est_inferred,
                    }
                    for agent, summary in self.usage_by_agent().items()
                },
            }

    @staticmethod
    def _aggregate(agent: str, records: list[UsageRecord]) -> AgentUsageSummary:
        """Agrega una lista de registros en un AgentUsageSummary.

        Args:
            agent: Nombre del agente del grupo.
            records: Registros del agente (orden cronologico de insercion).

        Returns:
            AgentUsageSummary con totales y conteos del grupo.
        """
        input_tokens = sum(rec.input_tokens for rec in records)
        output_tokens = sum(rec.output_tokens for rec in records)
        cache_hits = sum(1 for rec in records if rec.cache_read_tokens > 0)
        est_inferred = any(
            rec.cache_read_tokens > 0 or rec.cache_write_tokens > 0
            for rec in records
        )
        return AgentUsageSummary(
            agent=agent,
            calls=len(records),
            total_tokens=sum(rec.total() for rec in records),
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_hits=cache_hits,
            est_inferred=est_inferred,
        )
