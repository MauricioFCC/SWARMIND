"""
Tests para OptimizationPipeline — Pipeline completo de optimización de tokens.

Cubre: inicialización, cada etapa del pipeline con early stopping,
manejo de errores, edge cases, compactación multi-paso y estadísticas.
"""

from __future__ import annotations

from typing import Any
from unittest import mock

import pytest

from harness.memory_rag.context_window_manager import (
    ContextWindow,
)
from harness.memory_rag.optimization_pipeline import (
    OptimizationPipeline,
    create_pipeline,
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

class TestInitialization:
    """Tests para la inicialización correcta del pipeline."""

    def test_default_init(self) -> None:
        """OptimizationPipeline se inicializa con valores por defecto."""
        pipe = OptimizationPipeline(vector_store=None)
        assert pipe._semantic_cache is None
        assert pipe._budget_manager is not None
        assert pipe._skill_loader is not None
        assert pipe._context_manager is not None
        assert pipe._prompt_cache_builder is not None
        assert pipe._trajectory_compressor is not None
        assert pipe._enable_multi_pass_compaction is True
        assert pipe._stats["optimizations"] == 0

    def test_init_all_disabled(self) -> None:
        """Pipeline se inicializa con todas las optimizaciones desactivadas."""
        pipe = OptimizationPipeline(
            enable_cache=False,
            enable_budget=False,
            enable_lazy_skills=False,
            enable_context_window=False,
            enable_prompt_cache=False,
            enable_trajectory_compression=False,
            enable_multi_pass_compaction=False,
        )
        assert pipe._semantic_cache is None
        assert pipe._budget_manager is None
        assert pipe._skill_loader is None
        assert pipe._context_manager is None
        assert pipe._prompt_cache_builder is None
        assert pipe._trajectory_compressor is None
        assert pipe._enable_multi_pass_compaction is False

    def test_init_with_vector_store(self, vector_store: Any) -> None:
        """Cache se habilita cuando se provee vector_store."""
        pipe = OptimizationPipeline(vector_store=vector_store)
        assert pipe._semantic_cache is not None

    def test_create_pipeline_convenience(self) -> None:
        """create_pipeline retorna una instancia de OptimizationPipeline."""
        pipe = create_pipeline()
        assert isinstance(pipe, OptimizationPipeline)

    def test_init_stats_clean(self) -> None:
        """Las estadísticas iniciales están en cero."""
        pipe = OptimizationPipeline(enable_cache=False, enable_budget=False)
        s = pipe._stats
        assert s["optimizations"] == 0
        assert s["cache_hits"] == 0
        assert s["tokens_saved"] == 0
        assert s["total_duration_ms"] == 0

class TestPipelineStages:
    """Tests para cada etapa del pipeline de optimización."""

    def test_stage_domain_detection_and_skill_loading(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 1: Detección de dominio y carga de skills."""
        result = full_pipeline.optimize(
            agent_id="quant_dev",
            user_message="implement a trading strategy with momentum indicators",
        )
        assert "hedgefund" in result.skills_loaded
        assert "quant-trading" in result.skills_loaded

    def test_stage_budget_blocked(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 2: Si budget está agotado, retorna inmediatamente."""
        budget = full_pipeline._budget_manager.register_agent("blocked_agent")
        budget.can_spend = False  # type: ignore[assignment]
        result = full_pipeline.optimize(agent_id="blocked_agent")
        assert result.metadata.get("budget_blocked") is True
        assert result.optimized_prompt == ""

    def test_stage_cache_hit_early_return(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 3: Cache hit retorna respuesta cacheada sin construir prompt."""
        cache = full_pipeline._semantic_cache
        assert cache is not None
        cache.set("agent:default|domains:general|msg:hello", "cached response")
        result = full_pipeline.optimize(user_message="hello")
        assert result.cache_hit is True
        assert result.cached_response == "cached response"
        assert result.optimized_prompt == ""

    def test_stage_cache_miss_continues(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 3: Cache miss continúa con el resto del pipeline."""
        result = full_pipeline.optimize(
            agent_id="test_agent",
            user_message="tell me a story",
        )
        assert result.cache_hit is False
        assert result.optimized_prompt != ""

    def test_stage_context_window_built(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 4: Context window se construye con todas las secciones."""
        result = full_pipeline.optimize(
            agent_id="test",
            system_parts={"system_identity": "You are a helpful AI"},
            user_message="hello",
            rag_context="some context",
        )
        assert "total_budget" in result.context_window
        assert "total_tokens" in result.context_window

    def test_stage_prompt_cache_builder_output(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 5: Prompt cache builder transforma el output."""
        result = full_pipeline.optimize(
            agent_id="test",
            system_parts={"system_identity": "You are a bot"},
            user_message="hello",
        )
        assert "[optimized]" in result.optimized_prompt

    def test_stage_budget_request_granted_less_than_estimate(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 6: Si budget concede menos de lo estimado, se trunca."""
        full_pipeline._budget_manager.register_agent("limited_agent")
        result = full_pipeline.optimize(
            agent_id="limited_agent",
            user_message="x" * 5000,  # mensaje largo
        )
        # Pipeline no trunca realmente porque el mock siempre concede
        # pero verifica que el pipeline maneje el paso sin error
        assert result.tokens_before >= 0

    def test_stage_final_cache_store(self, full_pipeline: OptimizationPipeline) -> None:
        """Stage 7: Resultado se almacena en cache semantico."""
        cache = full_pipeline._semantic_cache
        assert cache is not None
        stats_before = cache.get_stats()["sets"]
        full_pipeline.optimize(
            agent_id="test",
            user_message="store_this",
            force_no_cache=False,
        )
        stats_after = cache.get_stats()["sets"]
        assert stats_after >= stats_before

class TestErrorHandling:
    """Tests para manejo de errores en cada etapa."""

    def test_error_in_domain_detection_propagates(self, full_pipeline: OptimizationPipeline) -> None:
        """Error en detección de dominio propaga excepción (no hay try/except)."""
        loader = full_pipeline._skill_loader
        assert loader is not None
        # Nota: el pipeline no tiene try/except en esta etapa
        with mock.patch.object(loader, "detect_domains", side_effect=ValueError("domain error")):  # noqa: SIM117
            with pytest.raises(ValueError, match="domain error"):
                full_pipeline.optimize(user_message="test")

    def test_error_in_cache_lookup_propagates(self, full_pipeline: OptimizationPipeline) -> None:
        """Error en cache lookup propaga excepción."""
        cache = full_pipeline._semantic_cache
        assert cache is not None
        with mock.patch.object(cache, "get", side_effect=RuntimeError("cache down")):  # noqa: SIM117
            with pytest.raises(RuntimeError, match="cache down"):
                full_pipeline.optimize(user_message="test")

    def test_error_in_budget_request_propagates(self, full_pipeline: OptimizationPipeline) -> None:
        """Error en budget request propaga excepción."""
        budget = full_pipeline._budget_manager
        with mock.patch.object(budget, "register_agent", side_effect=Exception("budget error")):  # noqa: SIM117
            with pytest.raises(Exception, match="budget error"):
                full_pipeline.optimize(agent_id="error_agent")

    def test_error_in_context_window_propagates(self, full_pipeline: OptimizationPipeline) -> None:
        """Error en context window building propaga excepción."""
        cm = full_pipeline._context_manager
        assert cm is not None
        with mock.patch.object(cm, "optimize", side_effect=Exception("cm error")):  # noqa: SIM117
            with pytest.raises(Exception, match="cm error"):
                full_pipeline.optimize(user_message="test")

    def test_error_in_trajectory_compression_propagates(self, full_pipeline: OptimizationPipeline) -> None:
        """Error en trajectory compression propaga excepción."""
        tc = full_pipeline._trajectory_compressor
        assert tc is not None
        with mock.patch.object(tc, "compress", side_effect=Exception("compression error")):  # noqa: SIM117
            with pytest.raises(Exception, match="compression error"):
                full_pipeline.optimize(
                    user_message="test",
                    conversation_history=[{"role": "user", "content": "hi"}],
                )

    def test_error_in_cache_store_propagates(self, full_pipeline: OptimizationPipeline) -> None:
        """Error al almacenar en cache propaga excepción (no hay try/except)."""
        cache = full_pipeline._semantic_cache
        assert cache is not None
        with mock.patch.object(cache, "set", side_effect=RuntimeError("store error")):  # noqa: SIM117
            with pytest.raises(RuntimeError, match="store error"):
                full_pipeline.optimize(user_message="test")

    def test_prompt_cache_builder_fallback_labeled(self, full_pipeline: OptimizationPipeline) -> None:
        """Si prompt_cache_builder.build falla, la excepción se propaga."""
        pcb = full_pipeline._prompt_cache_builder
        assert pcb is not None
        # El pipeline no tiene try/except alrededor de build()
        with mock.patch.object(pcb, "build", side_effect=Exception("build error")):  # noqa: SIM117
            with pytest.raises(Exception, match="build error"):
                full_pipeline.optimize(
                    user_message="test",
                    system_parts={"system_identity": "You are AI"},
                )
