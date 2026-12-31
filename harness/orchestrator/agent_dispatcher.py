"""
Agent Dispatcher — Skill-aware task routing.

Finds relevant procedural skills for a task description and includes them
in the dispatch context if the match is strong enough (>70% similarity).

SP-18: fachada sobre ``agent_dispatcher_support`` y ``agent_dispatcher_skills``;
re-exporta todos los simbolos historicos y conserva el comportamiento exacto.
"""

from __future__ import annotations

import functools
import logging
import os  # noqa: F401
import re  # noqa: F401
import uuid  # noqa: F401
from collections.abc import Mapping  # noqa: F401
from pathlib import Path
from typing import Any

import numpy as np  # noqa: F401

from harness.common import estimate_tokens  # noqa: F401
from harness.context.skill_inherit import (  # noqa: F401
    CompositionError,
    parse_inherit,
    resolve_inherit,
)
from harness.evolve_loop.feedback_scorer import score_outcome  # noqa: F401
from harness.evolve_loop.library_drift import LibraryDriftManager
from harness.evolve_loop.skill_generator import (  # noqa: F401
    REGISTRY_PATH,
    SkillGenerator,
)
from harness.memory_rag.lance_vector_store import (  # noqa: F401
    COLLECTION_PROCEDURAL_SKILLS,
    LanceVectorStore,
)
from harness.observability.token_telemetry import TokenTelemetry
from harness.orchestrator.agent_bus.kernel_bus import KernelBus
from harness.orchestrator.agent_dispatcher_skills import _AgentDispatcherSkillsMixin
from harness.orchestrator.agent_dispatcher_support import (  # noqa: F401
    _INHERIT_SEPARATOR,
    _INHERIT_TRUTHY,
    _OPENCODE_BASE_DIR,
    _YAML_MATCH_SIMILARITY,
    DISPATCH_OUTPUT_TOKENS,
    DISPATCH_TELEMETRY_ROLE,
    ENV_INHERIT_INJECT,
    NEGATIVE_TRIGGER_RE,
    SIMILARITY_THRESHOLD,
    VETO_CONTEXT_CHARS,
    VETO_TOKEN_MATCH,
    _append_inherit,
    _inherit_inject_enabled,
    _resolve_inherit_meta,
    _resolve_skill_path_by_name,
    _should_inject_inherit,
    _skill_description,
    apply_hard_veto,
    hard_veto_score,
)
from harness.orchestrator.hidden_body import (  # noqa: F401
    _body_keyword_score,
    combine_hidden_body_score,
    read_skill_body,
    tokenize,
)

logger = logging.getLogger(__name__)


class AgentDispatcher(_AgentDispatcherSkillsMixin):
    """
    Dispatches tasks to agents with optional skill injection.

    If a relevant skill exists (from skills_registry.yaml or LanceDB
    ``procedural_skills``), its .md content is included in the dispatch
    context so the agent can reuse known patterns.
    """

    def __init__(
        self,
        vector_store: LanceVectorStore | None = None,
        *,
        telemetry: TokenTelemetry | None = None,
        drift_manager: LibraryDriftManager | None = None,
        bus: KernelBus | None = None,
    ) -> None:
        """Inicializa la instancia de la clase.

        Args:
            vector_store: Store vectorial opcional para busqueda de skills.
            telemetry: Acumulador de telemetria de tokens (FR-2). Si es ``None``
                (default) no se registra nada: backward-compatible.
            drift_manager: Gestor de retiro por outcome (Library Drift). Si es
                ``None`` (default) el dispatcher no acumula utilidad de skills:
                backward-compatible.
            bus: KernelBus opcional para publicar ``agent.dispatch`` con
                ``trace_id`` correlacionado (AC-KN5). ``None`` = sin eventos.
        """
        self._vector_store = vector_store
        self._telemetry = telemetry
        self._drift_manager = drift_manager
        self._bus = bus
        self._stats: dict[str, Any] = {
            "total_dispatches": 0,
            "skill_matches": 0,
            "no_skill_matches": 0,
        }

    def _similarity_threshold(self) -> float:
        """Devuelve el umbral de similitud resuelto en esta fachada (parcheable)."""
        return SIMILARITY_THRESHOLD

    @staticmethod
    def _read_skill_file(path: str) -> str:
        """Lee el contenido crudo de un skill, prefiriendo la version .min.md.

        Args:
            path: Ruta del skill ``.md``.

        Returns:
            Contenido del ``.min.md`` si existe, si no el del ``.md``; cadena
            vacia si ninguno existe o falla la lectura (nunca lanza).

        Raises:
            No aplica: los errores de I/O se registran y degradan a ``""``.
        """
        try:
            p = Path(path)
            min_p = p.with_suffix('.min.md')
            if min_p.exists():
                return min_p.read_text(encoding='utf-8')
            if p.exists():
                return p.read_text(encoding='utf-8')
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "agent_dispatcher: WHAT: fallo leyendo skill '%s': %s. "
                "WHY: archivo inaccesible o corrupto. WHERE: _read_skill_file",
                path,
                exc,
            )
        return ""

    @staticmethod
    @functools.lru_cache(maxsize=64)
    def _read_skill_md(path: str, include_inherit: bool | None = None) -> str:
        """Read a skill .md file, prefer pre-compiled .min.md version.

        Si existe el archivo .min.md (pre-compilado), lo usa para ahorrar
        tokens (~40-60% menos). Si no, cae en el .md original.

        Args:
            path: Ruta del skill ``.md``.
            include_inherit: ``True`` anexa el contenido de ``inherit:``;
                ``False`` no lo anexa; ``None`` (default) usa la env
                ``SWARMIND_SKILL_INHERIT_INJECT`` (OFF por defecto).

        Returns:
            Contenido del skill; con la herencia anexada tras el marcador
            ``SWARMIND:SKILL-INHERIT-BEGIN`` cuando aplica. Cadena vacia si el
            archivo no existe.

        Raises:
            No aplica: nunca lanza; degrada con ``logger.warning``.
        """
        content = AgentDispatcher._read_skill_file(path)
        if not content or not _should_inject_inherit(include_inherit):
            return content
        return _append_inherit(content, path)

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def get_stats(self) -> dict[str, Any]:
        """Return dispatch statistics."""
        return dict(self._stats)

    def reset_stats(self) -> None:
        """Reset dispatch counters."""
        self._stats = {
            "total_dispatches": 0,
            "skill_matches": 0,
            "no_skill_matches": 0,
        }

    async def dispatch_async(
        self,
        agent_role: str,
        task_description: str,
        vector_store: Any | None = None,
        plan_context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Version ASYNC de dispatch(). Ejecuta en PARALELO:
        1. Busqueda de skill en LanceDB
        2. Contexto RAG
        3. Mensajes recientes del agent_bus
        4. Plan de ejecución (si existe)

        Args:
            plan_context: Optional dict with plan info (from TaskOrchestrator).
                         Includes: session_id, plan_summary, current_level,
                         previous_results, communication_log.
        """
        skill_result, context_result, messages = await self._gather_async_inputs(
            agent_role, task_description, vector_store
        )
        result = self._build_dispatch_result(
            agent_role, task_description, skill_result, context_result, messages
        )
        self._record_dispatch_telemetry(task_description, result["skill_context"])
        self._attach_plan_context(result, plan_context)
        return result

    async def _gather_async_inputs(
        self, agent_role: str, task_description: str, vector_store: Any | None
    ) -> tuple[Any, Any, Any]:
        """Lanza en paralelo skill, RAG y mensajes recientes via asyncio."""
        import asyncio

        from harness.memory_rag.context_assembler import ContextAssembler
        from harness.orchestrator.agent_bus import AgentBus

        store = vector_store or LanceVectorStore()
        assembler = ContextAssembler(store)
        bus = AgentBus(vector_store=store)

        # Paralelizar: skill, RAG, mensajes, y formateo del plan
        skill_task = asyncio.to_thread(self.find_skill_for_task, task_description)
        context_task = asyncio.to_thread(
            assembler.assemble, task_description, agent_role
        )
        messages_task = asyncio.to_thread(
            bus.get_channel_history, f"@{agent_role}", 10
        )
        skill_result, context_result, messages = await asyncio.gather(
            skill_task, context_task, messages_task
        )
        return skill_result, context_result, messages

    @staticmethod
    def _build_dispatch_result(
        agent_role: str, task_description: str,
        skill_result: dict[str, Any] | None, context_result: Any, messages: Any,
    ) -> dict[str, Any]:
        """Construye el dict base de resultado de un dispatch asincrono."""
        return {
            "agent": agent_role,
            "task": task_description,
            "used_skill": skill_result is not None,
            "skill_context": skill_result.get("content", "") if skill_result else "",
            "rag_context": context_result,
            "recent_messages": messages,
            "reasoning_mode": "guided_by_skill" if skill_result else "from_scratch",
        }

    @staticmethod
    def _attach_plan_context(
        result: dict[str, Any], plan_context: dict[str, Any] | None
    ) -> None:
        """Incluye el plan de ejecucion en el resultado si existe."""
        if not plan_context:
            return
        result["execution_plan"] = {
            "session_id": plan_context.get("session_id", ""),
            "plan_summary": plan_context.get("plan_summary", ""),
            "current_level": plan_context.get("current_level", []),
            "previous_results": plan_context.get("previous_results", []),
            "communication_log": plan_context.get("communication_log", []),
            "is_complete": plan_context.get("is_complete", False),
        }
        result["reasoning_mode"] = "guided_by_plan"

    async def dispatch_batch(
        self,
        tasks: list[tuple[str, str]],
        vector_store: Any | None = None,
    ) -> list[dict[str, Any]]:
        """
        Dispatch MULTIPLE tareas en PARALELO.
        Args:
            tasks: Lista de (agent_role, task_description)
        """
        import asyncio
        coros = [
            self.dispatch_async(role, task, vector_store)
            for role, task in tasks
        ]
        return await asyncio.gather(*coros)
