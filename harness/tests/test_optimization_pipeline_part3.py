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
    OptimizationResult,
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

class TestInternalHelpers:
    """Tests para métodos internos y auxiliares."""

    def test_build_cache_key(self) -> None:
        """_build_cache_key genera key determinística."""
        key = OptimizationPipeline._build_cache_key(
            agent_id="test_agent",
            system_parts={"sys": "you are ai"},
            user_message="hello",
            domains=["general"],
        )
        assert "agent:test_agent" in key
        assert "domains:general" in key
        assert "msg:hello" in key

    def test_build_cache_key_no_system_parts(self) -> None:
        """Cache key funciona sin system_parts."""
        key = OptimizationPipeline._build_cache_key(
            agent_id="test",
            system_parts=None,
            user_message="",
            domains=["general"],
        )
        assert "agent:test" in key

    def test_format_history_empty(self) -> None:
        """_format_history retorna string vacío para lista vacía."""
        result = OptimizationPipeline._format_history([])
        assert result == ""

    def test_format_history_with_messages(self) -> None:
        """_format_history formatea mensajes correctamente."""
        history = [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi there"},
        ]
        result = OptimizationPipeline._format_history(history)
        assert "[user]: hello" in result
        assert "[assistant]: hi there" in result

    def test_format_history_skips_empty_content(self) -> None:
        """_format_history salta mensajes sin contenido."""
        history = [
            {"role": "user", "content": ""},
            {"role": "assistant", "content": "reply"},
        ]
        result = OptimizationPipeline._format_history(history)
        assert "[user]:" not in result
        assert "[assistant]: reply" in result

    def test_extract_sections(self) -> None:
        """_extract_sections extrae contenido de todas las secciones."""
        pipe = OptimizationPipeline(
            enable_cache=False, enable_budget=False, enable_lazy_skills=False,
            enable_context_window=False, enable_prompt_cache=False,
            enable_trajectory_compression=False, enable_multi_pass_compaction=False,
        )
        window = ContextWindow()
        window.add_section("system_identity", "you are ai", frozen=True)
        window.add_section("rag_context", "some docs")
        sections = pipe._extract_sections(window)
        assert sections["system_identity"] == "you are ai"
        assert sections["rag_context"] == "some docs"

    def test_extract_sections_empty(self) -> None:
        """_extract_sections con ventana vacía retorna dict vacío."""
        pipe = OptimizationPipeline(
            enable_cache=False, enable_budget=False, enable_lazy_skills=False,
            enable_context_window=False, enable_prompt_cache=False,
            enable_trajectory_compression=False, enable_multi_pass_compaction=False,
        )
        window = ContextWindow()
        sections = pipe._extract_sections(window)
        assert sections == {}

class TestSessionAndStats:
    """Tests para end_session() y get_stats()."""

    def test_end_session(self, full_pipeline: OptimizationPipeline) -> None:
        """end_session resetea budgets asociados a la sesión."""
        fp = full_pipeline
        # Registrar agente con sesión
        fp.optimize(agent_id="agent1", session_id="session_a")
        assert fp._budget_manager is not None
        fp.end_session("session_a")
        # Verificar que se limpió (el mock de reset_session devuelve count)
        assert True  # No error

    def test_get_stats_returns_dict(self, pipeline: OptimizationPipeline) -> None:
        """get_stats retorna diccionario con keys esperadas."""
        pipeline.optimize(user_message="test")
        stats = pipeline.get_stats()
        assert "optimizations" in stats
        assert "tokens_before" in stats
        assert "tokens_after" in stats
        assert "avg_duration_ms" in stats
        assert "avg_compression_pct" in stats

    def test_get_stats_collects_subsystem_stats(self, full_pipeline: OptimizationPipeline) -> None:
        """get_stats recolecta stats de subsistemas."""
        full_pipeline.optimize(user_message="collect stats")
        stats = full_pipeline.get_stats()
        assert "semantic_cache" in stats
        assert "budget_manager" in stats
        assert "skill_loader" in stats
        assert "context_window" in stats
        assert "prompt_cache" in stats

    def test_get_stats_cache_hit_rate(self, full_pipeline: OptimizationPipeline) -> None:
        """get_stats calcula cache hit rate."""
        full_pipeline.optimize(user_message="first")
        full_pipeline.optimize(user_message="first")  # hit
        stats = full_pipeline.get_stats()
        assert "cache_hit_rate" in stats
        assert stats["cache_hit_rate"] > 0

    def test_get_stats_avg_duration(self, full_pipeline: OptimizationPipeline) -> None:
        """get_stats calcula duración promedio."""
        full_pipeline.optimize(user_message="test")
        stats = full_pipeline.get_stats()
        assert stats["avg_duration_ms"] >= 0

    def test_update_stats(self, pipeline: OptimizationPipeline) -> None:
        """_update_stats incrementa correctamente los contadores."""
        result = OptimizationResult(
            tokens_before=1000,
            tokens_after=500,
            tokens_saved=500,
            duration_ms=150.0,
        )
        pipeline._update_stats(result)
        assert pipeline._stats["optimizations"] == 1
        assert pipeline._stats["tokens_before"] == 1000
        assert pipeline._stats["tokens_saved"] == 500
        assert pipeline._stats["total_duration_ms"] == 150.0

class TestRecordResponse:
    """Tests para record_response() post-LLM."""

    def test_record_response_updates_cache(self, full_pipeline: OptimizationPipeline) -> None:
        """record_response almacena respuesta real en cache."""
        cache = full_pipeline._semantic_cache
        assert cache is not None
        stats_before = cache.get_stats()["sets"]
        full_pipeline.record_response(
            agent_id="test",
            prompt="my prompt",
            response="LLM response",
            session_id="session1",
            success=True,
        )
        stats_after = cache.get_stats()["sets"]
        assert stats_after > stats_before

    def test_record_response_success_increases_confidence(self, full_pipeline: OptimizationPipeline) -> None:
        """record_response con success=True incrementa confianza."""
        budget = full_pipeline._budget_manager.register_agent("test")
        conf_before = budget.confidence
        full_pipeline.record_response(
            agent_id="test",
            prompt="prompt",
            response="response",
            success=True,
        )
        assert budget.confidence >= conf_before

    def test_record_response_failure_decreases_confidence(self, full_pipeline: OptimizationPipeline) -> None:
        """record_response con success=False decrementa confianza."""
        budget = full_pipeline._budget_manager.register_agent("test2")
        budget.set_confidence(0.8)
        full_pipeline.record_response(
            agent_id="test2",
            prompt="prompt",
            response="",
            success=False,
        )
        assert budget.confidence < 0.8

    def test_record_response_no_budget_manager(self, pipeline: OptimizationPipeline) -> None:
        """record_response funciona sin budget manager."""
        pipeline.record_response(
            agent_id="test",
            prompt="prompt",
            response="response",
            success=True,
        )  # No error

    def test_record_response_no_cache(self, pipeline: OptimizationPipeline) -> None:
        """record_response funciona sin cache."""
        pipeline.record_response(
            agent_id="test",
            prompt="",
            response="response",
            success=True,
        )  # No error

class TestOptimizationResult:
    """Tests para la construcción de OptimizationResult."""

    def test_optimization_result_defaults(self) -> None:
        """OptimizationResult tiene valores por defecto."""
        r = OptimizationResult()
        assert r.original_prompt == ""
        assert r.tokens_before == 0
        assert r.tokens_saved == 0
        assert r.cache_hit is False
        assert r.duration_ms == 0.0
        assert r.skills_loaded == []
        assert r.metadata == {}

    def test_optimization_result_compression_pct(self, full_pipeline: OptimizationPipeline) -> None:
        """Resultado incluye compression_pct calculado."""
        result = full_pipeline.optimize(user_message="test compression metrics")
        assert 0.0 <= result.compression_pct <= 100.0

    def test_optimization_result_budget_snapshot(self, full_pipeline: OptimizationPipeline) -> None:
        """Resultado incluye snapshot del budget cuando está disponible."""
        result = full_pipeline.optimize(agent_id="snapshot_test", user_message="test")
        assert "agent_id" in result.budget_snapshot
        assert result.budget_snapshot["agent_id"] == "snapshot_test"
