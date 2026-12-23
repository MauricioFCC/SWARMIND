"""
Tests para OptimizationPipeline — Pipeline completo de optimización de tokens.

Cubre: inicialización, cada etapa del pipeline con early stopping,
manejo de errores, edge cases, compactación multi-paso y estadísticas.
"""

from __future__ import annotations

from typing import Any

import pytest

from harness.memory_rag.context_window_manager import (
    ContextWindow,
)
from harness.memory_rag.optimization_pipeline import (
    OptimizationPipeline,
)
from harness.memory_rag.token_budget import PRIORITY_NORMAL


class _MockTokenBudget:
    """Mock simplificado de TokenBudget para evitar inicialización real."""

    def __init__(self, agent_id: str = "default") -> None:
        self.agent_id = agent_id
        self.can_spend = True
        self.confidence = 0.0

    def set_confidence(self, val: float) -> None:
        self.confidence = val

    def request(self, pool: str, tokens: int) -> int:
        return tokens

    def commit(self, pool: str, tokens: int) -> None:
        pass

    def snapshot(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "total_budget": 4000,
            "total_used": 0,
            "total_remaining": 4000,
            "usage_pct": 0.0,
            "priority": PRIORITY_NORMAL,
            "confidence": self.confidence,
            "can_spend": self.can_spend,
            "pools": {},
            "parent_session": None,
        }

    def record_failure(self) -> None:
        pass

class _MockBudgetManager:
    """Mock de BudgetManager que devuelve _MockTokenBudget."""

    def __init__(self) -> None:
        self._budgets: dict[str, _MockTokenBudget] = {}

    def register_agent(
        self,
        agent_id: str = "default",
        priority: int = PRIORITY_NORMAL,
        session_id: str = "",
    ) -> _MockTokenBudget:
        if agent_id not in self._budgets:
            self._budgets[agent_id] = _MockTokenBudget(agent_id=agent_id)
        return self._budgets[agent_id]

    def get_budget(self, agent_id: str) -> _MockTokenBudget | None:
        return self._budgets.get(agent_id)

    def reset_session(self, session_id: str) -> int:
        count = 0
        for aid in list(self._budgets.keys()):
            del self._budgets[aid]
            count += 1
        return count

    def get_stats(self) -> dict[str, Any]:
        return {"session_budget": 24000, "agents_registered": len(self._budgets)}

class _MockSemanticCache:
    """Mock de SemanticCache para tests aislados."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}
        self._stats_data: dict[str, Any] = {
            "hits": 0, "misses": 0, "sets": 0, "total_requests": 0, "hit_rate": 0.0,
        }

    def get(self, prompt: str, agent_role: str = "*", threshold: float | None = None) -> str | None:
        self._stats_data["total_requests"] += 1
        result = self._store.get(prompt)
        if result is not None:
            self._stats_data["hits"] += 1
            return result
        self._stats_data["misses"] += 1
        return None

    def set(
        self,
        prompt: str,
        response: str,
        agent_role: str = "*",
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        self._store[prompt] = response
        self._stats_data["sets"] += 1
        return True

    def get_stats(self) -> dict[str, Any]:
        total = self._stats_data["total_requests"]
        self._stats_data["hit_rate"] = round(
            self._stats_data["hits"] / max(total, 1) * 100, 1
        )
        return dict(self._stats_data)

class _MockSkillLoader:
    """Mock de LazySkillLoader."""

    def __init__(self) -> None:
        self._stats: dict[str, Any] = {
            "tier1_tokens": 0, "tier2_tokens": 0, "tier3_tokens": 0,
            "loads_tier2": 0, "loads_tier3": 0, "hits": 0,
        }

    def detect_domains(self, message: str) -> list[str]:
        if "trading" in message.lower():
            return ["trading", "general"]
        return ["general"]

    def load_for_domain(self, domains: list[str]) -> dict[str, int]:
        return {"hedgefund": 2, "quant-trading": 2}

    def get_active_skills_context(self) -> str:
        return "## Loaded Skills\n### hedgefund (minified)\n..."

    def get_tier1_prompt(self, domain_filter: list[str] | None = None) -> str:
        return "## Available Skills\n- **hedgefund**: ..."

    def get_stats(self) -> dict[str, Any]:
        return dict(self._stats)

class _MockContextManager:
    """Mock de ContextWindowManager."""

    def __init__(self) -> None:
        self._sliding_window_size = 6
        self._stats: dict[str, Any] = {
            "optimizations": 0, "truncations": 0, "summarizations": 0,
            "tokens_before": 0, "tokens_after": 0, "tokens_saved": 0,
        }

    def optimize(self, window: ContextWindow) -> ContextWindow:
        self._stats["optimizations"] += 1
        return window

    def get_stats(self) -> dict[str, Any]:
        return dict(self._stats)

    def _compress_tool_outputs(self, section: Any) -> None:
        section.compressed = True

    def _summarize_conversation(self, section: Any) -> None:
        section.compressed = True

class _MockPromptCacheBuilder:
    """Mock de PromptCacheBuilder."""

    def __init__(self) -> None:
        self._stats: dict[str, Any] = {"builds": 0}

    def build(self, **kwargs: Any) -> str:
        self._stats["builds"] += 1
        user_msg = kwargs.get("user_message", "")
        system = kwargs.get("system_identity", "")
        return f"{system}\n[optimized]\n{user_msg}"

    def get_stats(self) -> dict[str, Any]:
        return dict(self._stats)

class _MockTrajectoryCompressor:
    """Mock de TrajectoryCompressor."""

    def compress(self, history: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return history

@pytest.fixture
def pipeline() -> OptimizationPipeline:
    """Pipeline con todos los componentes deshabilitados (control)."""
    return OptimizationPipeline(
        skills_dir=".",
        enable_cache=False,
        enable_budget=False,
        enable_lazy_skills=False,
        enable_context_window=False,
        enable_prompt_cache=False,
        enable_trajectory_compression=False,
        enable_multi_pass_compaction=False,
    )

@pytest.fixture
def full_pipeline() -> OptimizationPipeline:
    """Pipeline con todos los componentes mockeados."""
    pipe = OptimizationPipeline(
        skills_dir=".",
        enable_cache=False,  # inyectamos mock abajo
        enable_budget=False,
        enable_lazy_skills=False,
        enable_context_window=False,
        enable_prompt_cache=False,
        enable_trajectory_compression=False,
        enable_multi_pass_compaction=False,
    )
    # Inyectar mocks en privado
    pipe._semantic_cache = _MockSemanticCache()
    pipe._budget_manager = _MockBudgetManager()
    pipe._skill_loader = _MockSkillLoader()
    pipe._context_manager = _MockContextManager()
    pipe._prompt_cache_builder = _MockPromptCacheBuilder()
    pipe._trajectory_compressor = _MockTrajectoryCompressor()
    pipe._enable_multi_pass_compaction = True
    return pipe

class TestEdgeCases:
    """Tests para casos extremos del pipeline."""

    def test_empty_user_message(self, full_pipeline: OptimizationPipeline) -> None:
        """Pipeline maneja mensaje de usuario vacío."""
        result = full_pipeline.optimize(user_message="")
        assert result is not None
        assert isinstance(result.optimized_prompt, str)

    def test_force_no_cache(self, full_pipeline: OptimizationPipeline) -> None:
        """force_no_cache=true salta la busqueda en cache."""
        cache = full_pipeline._semantic_cache
        assert cache is not None
        # Poblar cache
        cache.set("agent:default|domains:general|msg:hello", "cached")
        # Con force_no_cache, debe ignorar cache
        result = full_pipeline.optimize(user_message="hello", force_no_cache=True)
        assert result.cache_hit is False

    def test_very_long_user_message(self, full_pipeline: OptimizationPipeline) -> None:
        """Mensaje de usuario extremadamente largo no rompe el pipeline."""
        long_msg = "hello " * 10000
        result = full_pipeline.optimize(user_message=long_msg)
        assert result is not None
        assert result.tokens_before > 0

    def test_zero_budget_pipeline(self) -> None:
        """Pipeline con presupuesto cero no falla."""
        pipe = OptimizationPipeline(total_budget=0, enable_cache=False)
        result = pipe.optimize(user_message="test")
        assert result is not None

    def test_no_system_parts(self, full_pipeline: OptimizationPipeline) -> None:
        """Pipeline funciona sin system_parts."""
        result = full_pipeline.optimize(user_message="test", system_parts=None)
        assert result is not None
        assert result.optimized_prompt != ""

    def test_all_components_disabled(self) -> None:
        """Pipeline completamente desnudo aún produce un resultado."""
        pipe = OptimizationPipeline(
            enable_cache=False,
            enable_budget=False,
            enable_lazy_skills=False,
            enable_context_window=False,
            enable_prompt_cache=False,
            enable_trajectory_compression=False,
            enable_multi_pass_compaction=False,
        )
        result = pipe.optimize(
            user_message="hello",
            system_parts={"test": "content"},
        )
        assert result.original_prompt != ""
        assert result.duration_ms >= 0

    def test_conversation_history_input(self, full_pipeline: OptimizationPipeline) -> None:
        """Pipeline maneja historial de conversación."""
        history = [
            {"role": "user", "content": "hi"},
            {"role": "assistant", "content": "hello"},
            {"role": "tool", "content": "result: ok"},
        ]
        result = full_pipeline.optimize(
            user_message="next step",
            conversation_history=history,
        )
        assert result is not None

    def test_tool_outputs_input(self, full_pipeline: OptimizationPipeline) -> None:
        """Pipeline maneja tool_outputs."""
        result = full_pipeline.optimize(
            user_message="process results",
            tool_outputs="Tool: calculator\nResult: 42\nStatus: success",
        )
        assert result is not None

class TestMultiPassCompaction:
    """Tests para la compactación multi-etapa con early stopping."""

    def test_compaction_pipeline_disabled(self) -> None:
        """Compaction pipeline no se ejecuta cuando está deshabilitado."""
        pipe = OptimizationPipeline(
            enable_context_window=False,
            enable_multi_pass_compaction=False,
        )
        window = ContextWindow(total_budget=1000)
        window.add_section("tool_outputs", "x" * 2000, max_tokens=100)
        result = pipe._run_compaction_pipeline(window, 500)
        assert result is window

    def test_compaction_pipeline_no_context_manager(self, pipeline: OptimizationPipeline) -> None:
        """Sin context_manager, compaction retorna la ventana intacta."""
        window = ContextWindow(total_budget=1000)
        result = pipeline._run_compaction_pipeline(window, 500)
        assert result is window

    def test_compaction_early_stop_budget_met(self, full_pipeline: OptimizationPipeline) -> None:
        """Early stopping: si budget ya está satisfecho, no aplica stages."""
        window = ContextWindow(total_budget=10000)
        window.add_section("system_identity", "hi", frozen=True)
        # total_tokens = 1, budget_target = 5000 -> ya cumple
        result = full_pipeline._run_compaction_pipeline(window, 5000)
        assert result is window

    def test_stage_tool_result_compaction(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 1: ToolResultCompaction comprime tool outputs."""
        cm = full_pipeline._context_manager
        assert cm is not None
        window = ContextWindow(total_budget=100)
        window.add_section("tool_outputs", "Tool: calc\nResult: " + "x" * 500, max_tokens=50)
        full_pipeline._stage_tool_result_compaction(window, 50)
        # El mock de _compress_tool_outputs solo setea compressed=True
        tool_sec = window.get_section("tool_outputs")
        assert tool_sec is not None
        assert tool_sec.compressed is True

    def test_stage_tool_result_noop_if_no_tool_sec(self, full_pipeline: OptimizationPipeline) -> None:
        """ToolResultCompaction es no-op si no hay tool_outputs."""
        window = ContextWindow(total_budget=100)
        full_pipeline._stage_tool_result_compaction(window, 50)  # no error

    def test_stage_summarization_compaction(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 2: SummarizationCompaction resume historial."""
        cm = full_pipeline._context_manager
        assert cm is not None
        window = ContextWindow(total_budget=100)
        window.add_section("conversation_history", "[user]: hi\n\n[assistant]: hello\n\n[x]: " + "y" * 300, max_tokens=50)
        full_pipeline._stage_summarization_compaction(window, 50)
        conv_sec = window.get_section("conversation_history")
        assert conv_sec is not None
        assert conv_sec.compressed is True

    def test_stage_summarization_noop_if_no_conv_sec(self, full_pipeline: OptimizationPipeline) -> None:
        """SummarizationCompaction es no-op si no hay conversation_history."""
        window = ContextWindow(total_budget=100)
        full_pipeline._stage_summarization_compaction(window, 50)  # no error

    def test_stage_sliding_window_compaction(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 3: SlidingWindowCompaction mantiene solo últimos N bloques."""
        cm = full_pipeline._context_manager
        assert cm is not None
        cm._sliding_window_size = 3  # type: ignore[assignment]
        blocks = "\n\n".join([f"[user]: msg {i}" for i in range(10)])
        window = ContextWindow(total_budget=100)
        window.add_section("conversation_history", blocks, max_tokens=500)
        full_pipeline._stage_sliding_window_compaction(window, 50)
        conv_sec = window.get_section("conversation_history")
        assert conv_sec is not None
        # Debe tener solo 3 bloques
        assert len(conv_sec.content.split("\n\n")) == 3

    def test_stage_sliding_window_noop_if_fits(self, full_pipeline: OptimizationPipeline) -> None:
        """SlidingWindow no actúa si hay menos bloques que window_size."""
        window = ContextWindow(total_budget=100)
        window.add_section("conversation_history", "[user]: hi\n\n[assistant]: hello", max_tokens=500)
        full_pipeline._stage_sliding_window_compaction(window, 50)
        conv_sec = window.get_section("conversation_history")
        assert conv_sec is not None
        assert conv_sec.compressed is False

    def test_stage_truncation_compaction(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 4: TruncationCompaction trunca tool outputs como último recurso."""
        window = ContextWindow(total_budget=100)
        sec = window.add_section("tool_outputs", "x" * 2000, max_tokens=10)
        sec._token_estimator = None  # forzar chars/4
        full_pipeline._stage_truncation_compaction(window, 50)
        assert sec.content.endswith("[...truncated...]")

    def test_stage_truncation_noop_if_not_over_budget(self, full_pipeline: OptimizationPipeline) -> None:
        """TruncationCompaction es no-op si la sección no excede budget."""
        window = ContextWindow(total_budget=100)
        window.add_section("tool_outputs", "ok", max_tokens=500)
        full_pipeline._stage_truncation_compaction(window, 50)
        tool_sec = window.get_section("tool_outputs")
        assert tool_sec is not None
        assert tool_sec.compressed is False

    def test_stage_truncation_noop_if_frozen(self, full_pipeline: OptimizationPipeline) -> None:
        """TruncationCompaction no modifica secciones congeladas."""
        window = ContextWindow(total_budget=100)
        window.add_section("tool_outputs", "x" * 2000, max_tokens=10, frozen=True)
        full_pipeline._stage_truncation_compaction(window, 50)
        tool_sec = window.get_section("tool_outputs")
        assert tool_sec is not None
        assert tool_sec.compressed is False

    def test_compaction_full_pipeline_sequence(self, full_pipeline: OptimizationPipeline) -> None:
        """Pipeline completo de 4 etapas se ejecuta sin error."""
        window = ContextWindow(total_budget=100)
        window.add_section("tool_outputs", "Tool: calc\n" + "x" * 800, max_tokens=50)
        window.add_section("conversation_history", "\n\n".join([f"[user]: msg {i}" for i in range(15)]), max_tokens=50)
        result = full_pipeline._run_compaction_pipeline(window, 50)
        assert result is window
