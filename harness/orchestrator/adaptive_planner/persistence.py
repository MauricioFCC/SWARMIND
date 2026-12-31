"""AdaptivePlanner persistence — mixin con ``_save`` y ``_load``.

Extraccion mecanica de los metodos de persistencia de la clase
``AdaptivePlanner`` del modulo original
``harness/orchestrator/adaptive_planner.py`` (sin cambios de logica
ni firmas).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .models import PlanFeedback, PlanStrategy, StrategyStats

logger = logging.getLogger(__name__)


class _PersistenceMixin:
    """Mixin con la persistencia de estadisticas a disco."""

    _storage_path: str
    _strategy_stats: dict[str, StrategyStats]
    _best_strategies: dict[str, tuple[PlanStrategy, float]]
    _feedback_history: list[PlanFeedback]

    def _save(self) -> None:
        """Persiste estadísticas a disco."""
        if not self._storage_path:
            return

        Path(self._storage_path).parent.mkdir(parents=True, exist_ok=True)

        data = {
            "strategy_stats": {
                k: v.to_dict() for k, v in self._strategy_stats.items()
            },
            "best_strategies": {
                k: (v[0].value, v[1])
                for k, v in self._best_strategies.items()
            },
            "feedback_count": len(self._feedback_history),
            "updated_at": datetime.now(UTC).isoformat(),
        }

        with open(self._storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def _load(self) -> None:
        """Carga estadisticas desde disco."""
        if not self._storage_path or not Path(self._storage_path).exists():
            return
        try:
            with open(self._storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self._apply_stats(data.get("strategy_stats", {}))
            self._restore_best_strategies(data.get("best_strategies", {}))
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("AdaptivePlanner: error loading stats: %s", e)

    def _apply_stats(self, raw_stats: dict[str, Any]) -> None:
        """Aplica las estadisticas persistidas a las estrategias conocidas."""
        for s_name, s_data in raw_stats.items():
            if s_name not in self._strategy_stats:
                continue
            stats = self._strategy_stats[s_name]
            stats.total_uses = s_data.get("total_uses", 0)
            stats.total_successes = s_data.get("total_successes", 0)
            stats.total_failures = s_data.get("total_failures", 0)
            stats.avg_duration_ms = s_data.get("avg_duration_ms", 0.0)
            stats.avg_success_rate = s_data.get("avg_success_rate", 0.0)
            stats.last_used = s_data.get("last_used", "")

    def _restore_best_strategies(self, raw: dict[str, Any]) -> None:
        """Restaura las mejores estrategias, descartando valores invalidos."""
        for key, (s_value, confidence) in raw.items():
            try:
                strategy = PlanStrategy(s_value)
                self._best_strategies[key] = (strategy, confidence)
            except ValueError as exc:
                logger.warning(
                    "WHAT=estrategia persistida descartada '%s' WHY=valor no "
                    "reconocido por PlanStrategy (%s) WHERE=_PersistenceMixin._load",
                    s_value,
                    exc,
                )
