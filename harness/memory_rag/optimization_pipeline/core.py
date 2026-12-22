"""Clase principal ``OptimizationPipeline`` para el paquete homonimo.

Extraido mecanicamente de ``optimization_pipeline.py`` (regla AGR < 500
lineas). Contiene la API publica (``__init__``, ``optimize``,
``record_response``, ``end_session``, ``get_stats``) y la funcion de
conveniencia ``create_pipeline``. Los helpers de compactacion y de
construccion de contexto se componen via mixins.
"""
from __future__ import annotations

import logging
import time
from typing import Any

from ..context_window_manager import ContextWindowManager
from ..prompt_cache_builder import PromptCacheBuilder
from ..semantic_cache import SemanticCache
from ..skill_loader import LazySkillLoader
from ..token_budget import (
    PRIORITY_NORMAL,
    BudgetManager,
    TokenBudget,
)
from ..trajectory_compressor import TrajectoryCompressor
from .compaction import _CompactionPipelineMixin
from .context_builder import _ContextBuilderMixin
from .models import OptimizationResult

logger = logging.getLogger("harness.memory_rag.optimization_pipeline")


def _build_budget(total_budget: int) -> BudgetManager:
    """Crea el ``BudgetManager`` con presupuestos derivados del total."""
    return BudgetManager(
        session_budget=total_budget * 2,
        default_agent_budget=total_budget // 3,
    )


def _build_skill_loader(skills_dir: str) -> LazySkillLoader:
    """Crea el ``LazySkillLoader`` con descubrimiento automatico."""
    return LazySkillLoader(skills_dir=skills_dir, auto_discover=True)


# ---------------------------------------------------------------------------
# Optimization Pipeline
# ---------------------------------------------------------------------------

class OptimizationPipeline(_CompactionPipelineMixin, _ContextBuilderMixin):
    """
    Pipeline completo de optimizacion para llamadas LLM.

    Orden de operaciones:
      1. Domain Detection -> determinar dominios relevantes
      2. Lazy Skill Loading -> cargar solo skills necesarios
      3. Budget Check -> verificar presupuesto de tokens
      4. Semantic Cache Lookup -> buscar respuesta cacheada
      5. Context Assembly -> ensamblar contexto optimizado
      6. Multi-Pass Compaction -> pipeline multi-etapa (Microsoft 2026)
      7. Context Window Management -> comprimir a budget
      8. Prompt Cache Structure -> reorganizar para cache provider
      9. Output -> prompt optimizado listo para LLM

    Uso:
        pipeline = OptimizationPipeline()
        result = pipeline.optimize(
            agent_id="quant_dev",
            system_parts={...},
            user_message="analyze this...",
            rag_context=...,
        )
        if result.cache_hit:
            return result.cached_response
        # else: send result.optimized_prompt to LLM
    """

    def __init__(
        self,
        skills_dir: str = ".opencode/skills",
        vector_store: Any | None = None,
        enable_cache: bool = True,
        enable_budget: bool = True,
        enable_lazy_skills: bool = True,
        enable_context_window: bool = True,
        enable_prompt_cache: bool = True,
        enable_trajectory_compression: bool = True,
        enable_multi_pass_compaction: bool = True,
        total_budget: int = 12000,
    ) -> None:
        """Inicializa el pipeline con los componentes habilitados."""
        self._semantic_cache = SemanticCache(vector_store=vector_store) if enable_cache and vector_store else None
        self._budget_manager = _build_budget(total_budget) if enable_budget else None
        self._skill_loader = _build_skill_loader(skills_dir) if enable_lazy_skills else None
        self._context_manager = ContextWindowManager(total_budget=total_budget) if enable_context_window else None
        self._prompt_cache_builder = PromptCacheBuilder(min_cache_prefix=1024) if enable_prompt_cache else None
        self._trajectory_compressor = TrajectoryCompressor() if enable_trajectory_compression else None
        self._enable_multi_pass_compaction = enable_multi_pass_compaction
        self._stats: dict[str, Any] = self._initial_stats()
        logger.info(
            "OptimizationPipeline initialized "
            "(cache=%s, budget=%s, lazy_skills=%s, ctx_window=%s, "
            "prompt_cache=%s, traj_compress=%s, multi_pass=%s)",
            enable_cache, enable_budget, enable_lazy_skills,
            enable_context_window, enable_prompt_cache,
            enable_trajectory_compression, enable_multi_pass_compaction,
        )

    @staticmethod
    def _initial_stats() -> dict[str, Any]:
        """Devuelve el contador de estadisticas inicial del pipeline."""
        return {
            "optimizations": 0,
            "cache_hits": 0,
            "cache_misses": 0,
            "tokens_before": 0,
            "tokens_after": 0,
            "tokens_saved": 0,
            "total_duration_ms": 0,
        }

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def optimize(
        self, *, agent_id: str = "default", session_id: str = "",
        system_parts: dict[str, str] | None = None, user_message: str = "",
        rag_context: str = "", conversation_history: list[dict[str, Any]] | None = None,
        tool_outputs: str = "", agent_priority: int = PRIORITY_NORMAL,
        force_no_cache: bool = False, **kwargs,
    ) -> OptimizationResult:
        """Optimize a complete LLM call and return ``OptimizationResult``."""
        start_time = time.time()
        result = OptimizationResult()
        domains = self._prepare_skills(user_message, result)
        budget, blocked = self._reservar_budget(agent_id, agent_priority, session_id, result, start_time)
        if blocked:
            return result
        if self._lookup_cache(
            agent_id, system_parts, user_message, domains, budget, result,
            start_time, force_no_cache,
        ):
            return result
        window = self._ventana_optimizada(
            agent_id, system_parts, user_message, rag_context,
            conversation_history, tool_outputs, domains)
        result.context_window = window.to_dict()
        optimized = self._construir_prompt(window, user_message)
        optimized, token_estimate = self._aplicar_budget(optimized, budget)
        self._store_cache(agent_id, session_id, system_parts, user_message, domains, result, force_no_cache)
        self._finalizar_resultado(result, window, optimized, token_estimate, start_time, budget)
        return result

    def _prepare_skills(self, user_message: str, result: OptimizationResult) -> list[str]:
        """Detecta dominios y carga skills perezosas para el mensaje."""
        domains = ["general"]
        if self._skill_loader and user_message:
            domains = self._skill_loader.detect_domains(user_message)
            loaded = self._skill_loader.load_for_domain(domains)
            result.skills_loaded = list(loaded.keys())
            logger.debug("Domains: %s, skills loaded: %s", domains, list(loaded.keys()))
        return domains

    def _reservar_budget(
        self,
        agent_id: str,
        agent_priority: int,
        session_id: str,
        result: OptimizationResult,
        start_time: float,
    ) -> tuple[TokenBudget | None, bool]:
        """Registra el agente en budget; devuelve ``(budget, bloqueado)``."""
        if not self._budget_manager:
            return None, False
        budget = self._budget_manager.register_agent(
            agent_id=agent_id, priority=agent_priority, session_id=session_id
        )
        if budget.can_spend:
            return budget, False
        result.metadata["budget_blocked"] = True
        result.metadata["reason"] = "Token budget exhausted or high confidence"
        result.optimized_prompt = ""
        result.duration_ms = (time.time() - start_time) * 1000
        self._update_stats(result)
        return budget, True

    def _lookup_cache(
        self, agent_id: str, system_parts: dict[str, str] | None, user_message: str,
        domains: list[str], budget: TokenBudget | None, result: OptimizationResult,
        start_time: float, force_no_cache: bool,
    ) -> bool:
        """Busca en cache semantica; en hit completa ``result`` y devuelve True."""
        if not self._semantic_cache or force_no_cache:
            return False
        full_prompt = self._build_cache_key(
            agent_id=agent_id, system_parts=system_parts,
            user_message=user_message, domains=domains,
        )
        cached = self._semantic_cache.get(prompt=full_prompt, agent_role=agent_id)
        if not cached:
            self._stats["cache_misses"] += 1
            return False
        result.cache_hit = True
        result.cached_response = cached
        result.optimized_prompt = ""
        result.tokens_saved = len(full_prompt) // 4
        result.duration_ms = (time.time() - start_time) * 1000
        if budget:
            budget.set_confidence(0.95)
        self._stats["cache_hits"] += 1
        self._update_stats(result)
        logger.debug("Cache HIT for agent '%s'", agent_id)
        return True

    def _ventana_optimizada(
        self,
        agent_id: str,
        system_parts: dict[str, str] | None,
        user_message: str,
        rag_context: str,
        conversation_history: list[dict[str, Any]] | None,
        tool_outputs: str,
        domains: list[str],
    ) -> Any:
        """Construye la ventana de contexto, compacta y comprime historial."""
        window = self._build_context_window(
            agent_id=agent_id, system_parts=system_parts or {},
            user_message=user_message, rag_context=rag_context,
            conversation_history=conversation_history,
            tool_outputs=tool_outputs, domains=domains,
        )
        if self._context_manager and self._enable_multi_pass_compaction:
            window = self._run_compaction_pipeline(window, window.total_budget)
        if self._context_manager:
            window = self._context_manager.optimize(window)
        if self._trajectory_compressor and conversation_history:
            self._trajectory_compressor.compress(conversation_history)
        return window

    def _construir_prompt(self, window: Any, user_message: str) -> str:
        """Construye el prompt cache-friendly o etiquetado desde la ventana."""
        if self._prompt_cache_builder:
            sections = self._extract_sections(window)
            return self._prompt_cache_builder.build(
                **sections, user_message=user_message
            )
        return window.to_prompt(format="labeled")

    def _aplicar_budget(
        self, optimized: str, budget: TokenBudget | None
    ) -> tuple[str, int]:
        """Solicita tokens al budget y trunca; devuelve ``(prompt, estimado)``."""
        token_estimate = len(optimized) // 4
        if self._budget_manager and budget:
            granted = budget.request("system", token_estimate)
            if granted < token_estimate:
                max_chars = granted * 4
                if len(optimized) > max_chars:
                    optimized = optimized[:max_chars] + "\n[... truncated to budget ...]"
        return optimized, token_estimate

    def _store_cache(
        self,
        agent_id: str,
        session_id: str,
        system_parts: dict[str, str] | None,
        user_message: str,
        domains: list[str],
        result: OptimizationResult,
        force_no_cache: bool,
    ) -> None:
        """Guarda el prompt pendiente en la cache semantica si esta habilitada."""
        if not self._semantic_cache or force_no_cache:
            return
        cache_key = self._build_cache_key(
            agent_id=agent_id, system_parts=system_parts,
            user_message=user_message, domains=domains,
        )
        self._semantic_cache.set(
            prompt=cache_key,
            response="[PENDING]",
            agent_role=agent_id,
            metadata={
                "agent_id": agent_id,
                "session_id": session_id,
                "domains": domains,
                "skills_loaded": result.skills_loaded,
            },
        )

    def _finalizar_resultado(
        self,
        result: OptimizationResult,
        window: Any,
        optimized: str,
        token_estimate: int,
        start_time: float,
        budget: TokenBudget | None,
    ) -> None:
        """Completa los campos finales del resultado y actualiza estadisticas."""
        result.original_prompt = window.to_prompt(format="labeled")
        result.optimized_prompt = optimized
        result.tokens_before = token_estimate
        result.tokens_after = len(optimized) // 4
        result.tokens_saved = result.tokens_before - result.tokens_after
        result.compression_pct = round(
            (1 - result.tokens_after / max(result.tokens_before, 1)) * 100, 1
        )
        result.duration_ms = (time.time() - start_time) * 1000
        if budget:
            result.budget_snapshot = budget.snapshot()
        self._update_stats(result)

    def record_response(
        self,
        agent_id: str,
        prompt: str,
        response: str,
        session_id: str = "",
        success: bool = True,
    ) -> None:
        """Record an LLM response for cache updating and budget tracking."""
        if self._semantic_cache and prompt:
            self._semantic_cache.set(
                prompt=prompt,
                response=response,
                agent_role=agent_id,
                metadata={"session_id": session_id, "success": success},
            )
        budget = self._budget_manager.get_budget(agent_id) if self._budget_manager else None
        if budget:
            self._aplicar_resultado_budget(budget, len(prompt) // 4, success)

    def _aplicar_resultado_budget(self, budget: Any, tokens: int, success: bool) -> None:
        """Actualiza confianza y consumo del budget segun exito/fallo."""
        if success:
            budget.set_confidence(min(1.0, budget.confidence + 0.1))
            budget.commit("system", tokens)
            return
        budget.set_confidence(max(0.0, budget.confidence - 0.2))
        if hasattr(budget, "record_failure"):
            budget.record_failure()

    # ------------------------------------------------------------------
    # Session management
    # ------------------------------------------------------------------

    def end_session(self, session_id: str) -> None:
        """Clean up resources for a session."""
        if self._budget_manager:
            count = self._budget_manager.reset_session(session_id)
            logger.debug("Session '%s' ended: %d budgets reset", session_id, count)

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def get_stats(self) -> dict[str, Any]:
        """Return pipeline statistics."""
        stats = dict(self._stats)
        self._collect_subsystem_stats(stats)
        avg_duration = stats.get("total_duration_ms", 0) / max(stats.get("optimizations", 1), 1)
        stats["avg_duration_ms"] = round(avg_duration, 1)
        total_before = stats.get("tokens_before", 1)
        stats["avg_compression_pct"] = (
            round(stats["tokens_saved"] / total_before * 100, 1)
            if total_before > 0
            else 0.0
        )
        total_requests = stats.get("cache_hits", 0) + stats.get("cache_misses", 1)
        stats["cache_hit_rate"] = round(
            stats.get("cache_hits", 0) / max(total_requests, 1) * 100, 1
        )
        return stats

    def _collect_subsystem_stats(self, stats: dict[str, Any]) -> None:
        """Anade a ``stats`` las estadisticas de cada subsistema activo."""
        componentes = (
            ("semantic_cache", self._semantic_cache),
            ("budget_manager", self._budget_manager),
            ("skill_loader", self._skill_loader),
            ("context_window", self._context_manager),
            ("prompt_cache", self._prompt_cache_builder),
        )
        for clave, componente in componentes:
            if componente:
                stats[clave] = componente.get_stats()


# ---------------------------------------------------------------------------
# Convenience
# ---------------------------------------------------------------------------

def create_pipeline(**kwargs) -> OptimizationPipeline:
    """Create a pre-configured optimization pipeline."""
    return OptimizationPipeline(**kwargs)
