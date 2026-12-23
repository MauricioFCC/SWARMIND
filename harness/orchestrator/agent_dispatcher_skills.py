"""Mixin de skills de AgentDispatcher (busqueda, despacho y telemetria).

WHAT: implementa ``find_skill_for_task``, ``dispatch`` y helpers asociados.
WHY: separa la logica de skills de la fachada sin ciclos de imports.
WHERE: heredado por ``AgentDispatcher`` en ``agent_dispatcher``.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import numpy as np

from harness.common import estimate_tokens
from harness.evolve_loop.feedback_scorer import score_outcome
from harness.evolve_loop.skill_generator import REGISTRY_PATH, SkillGenerator
from harness.memory_rag.lance_vector_store import COLLECTION_PROCEDURAL_SKILLS
from harness.orchestrator.agent_dispatcher_support import (
    _YAML_MATCH_SIMILARITY,
    DISPATCH_OUTPUT_TOKENS,
    DISPATCH_TELEMETRY_ROLE,
    _resolve_inherit_meta,
    _resolve_skill_path_by_name,
    apply_hard_veto,
)
from harness.orchestrator.hidden_body import (
    _body_keyword_score,
    combine_hidden_body_score,
    read_skill_body,
    tokenize,
)

logger = logging.getLogger("harness.orchestrator.agent_dispatcher")


class _AgentDispatcherSkillsMixin:
    """Metodos de busqueda de skills, despacho y telemetria de ``AgentDispatcher``."""

    _vector_store: Any
    _telemetry: Any
    _drift_manager: Any
    _bus: Any
    _stats: dict[str, Any]
    _similarity_threshold: Callable[[], float]
    _read_skill_md: Any

    def find_skill_for_task(self, task_description: str) -> dict[str, Any] | None:
        """
        Find the best-matching skill for a task description.

        Search order:
          1. YAML registry (``skills_registry.yaml``) — keyword match.
          2. LanceDB ``procedural_skills`` — vector similarity.

        Returns:
            The best-matching skill dict with keys (name, path, domain, agent,
            trigger, content, similarity), or ``None``.
        """
        # Lazy import: yaml solo se necesita si hay registro YAML que leer
        import yaml  # noqa: F401

        query_lower = task_description.lower()
        registry_match = self._match_registry_skill(task_description, query_lower)
        if registry_match is not None:
            return registry_match

        if self._vector_store is not None:
            lancedb_match, decided = self._match_lancedb_skill(
                task_description, query_lower
            )
            if decided:
                return lancedb_match

        logger.debug("No skill found for: %s", task_description[:80])
        return None

    def _match_registry_skill(
        self, task_description: str, query_lower: str
    ) -> dict[str, Any] | None:
        """Busca en YAML registry; aplica veto duro y construye el resultado."""
        registry_match = SkillGenerator.find_in_registry(query_lower)
        if not registry_match:
            return None
        if not apply_hard_veto([registry_match], task_description):
            logger.info(
                "hard-veto: skill '%s' vetada para la tarea (anti-trigger)",
                registry_match.get("name"),
            )
            return None
        return self._build_registry_skill(registry_match, task_description)

    def _build_registry_skill(
        self, registry_match: dict[str, Any], task_description: str
    ) -> dict[str, Any]:
        """Completa el match YAML con contenido, herencia y score de cuerpo."""
        skill_path = registry_match.get("path", "") or _resolve_skill_path_by_name(
            str(registry_match.get("name", ""))
        )
        content = self._read_skill_md(skill_path) if skill_path else ""
        inherited, inherited_ok = _resolve_inherit_meta(skill_path)
        body = read_skill_body(skill_path)
        body_score = _body_keyword_score(body, tokenize(task_description))
        similarity = (
            combine_hidden_body_score(_YAML_MATCH_SIMILARITY, body_score)
            if body
            else _YAML_MATCH_SIMILARITY
        )
        logger.info(
            "Skill found in YAML registry: %s (path=%s, body_score=%.2f)",
            registry_match.get("name"), skill_path, body_score,
        )
        return {
            **registry_match,
            "content": content,
            "similarity": similarity,  # YAML keyword + hidden-body
            "body_score": body_score,
            "inherited": inherited,
            "inherited_ok": inherited_ok,
        }

    def _match_lancedb_skill(
        self, task_description: str, query_lower: str
    ) -> tuple[dict[str, Any] | None, bool]:
        """Busca en LanceDB; retorna (match, decidido) aplicando veto duro."""
        lancedb_match = self._search_lancedb_skills(query_lower)
        if lancedb_match and lancedb_match.get("similarity", 0) >= self._similarity_threshold():
            if not apply_hard_veto([lancedb_match], task_description):
                logger.info(
                    "hard-veto: skill '%s' vetada para la tarea (anti-trigger)",
                    lancedb_match.get("name"),
                )
                return None, True
            return lancedb_match, True
        return None, False

    def dispatch(
        self, agent_role: str, task_description: str, *,
        trace_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Dispatch a task to an agent, optionally including skill context.

        Args:
            agent_role: The target agent (e.g. "software-engineer").
            task_description: What needs to be done.
            trace_id: Correlación req/resp (AC-KN5); si se omite se genera.

        Returns:
            Dict with:
              - ``agent``: The target agent role.
              - ``task``: The task description.
              - ``used_skill``: Whether a skill was injected.
              - ``skill_context``: The skill .md content (or empty str).
              - ``reasoning_mode``: "from_scratch" or "guided_by_skill".
              - ``trace_id``: Correlación del despacho (para logs/event store).
        """
        self._stats["total_dispatches"] += 1
        trace = trace_id or uuid.uuid4().hex
        skill = self.find_skill_for_task(task_description)
        result = self._build_dispatch_base(agent_role, task_description, trace)
        self._apply_skill_or_scratch(result, skill, agent_role)
        self._record_dispatch_telemetry(task_description, result["skill_context"])
        self._emit_dispatch(trace, result)
        return result

    @staticmethod
    def _build_dispatch_base(
        agent_role: str, task_description: str, trace: str
    ) -> dict[str, Any]:
        """Construye el resultado base del dispatch (sin skill aplicado)."""
        return {
            "agent": agent_role,
            "task": task_description,
            "used_skill": False,
            "skill_context": "",
            "reasoning_mode": "from_scratch",
            "trace_id": trace,
        }

    def _apply_skill_or_scratch(
        self, result: dict[str, Any], skill: dict[str, Any] | None, agent_role: str
    ) -> None:
        """Inyecta el skill en el resultado o registra el fallback from_scratch."""
        if skill is not None and skill.get("similarity", 0) >= self._similarity_threshold():
            result["used_skill"] = True
            result["skill_context"] = skill.get("content", "")
            result["reasoning_mode"] = "guided_by_skill"
            result["skill_name"] = skill.get("name", "")
            self._stats["skill_matches"] += 1
            logger.info(
                "Dispatch @%s guided by skill '%s' (sim=%.2f)",
                agent_role,
                skill.get("name"),
                skill.get("similarity", 0),
            )
        else:
            result["reasoning_mode"] = "from_scratch"
            self._stats["no_skill_matches"] += 1
            logger.info(
                "Dispatch @%s from scratch (no skill match > %.0f%%)",
                agent_role,
                self._similarity_threshold() * 100,
            )

    def _emit_dispatch(self, trace: str, result: Mapping[str, Any]) -> None:
        """Publica ``agent.dispatch`` con el ``trace_id`` correlacionado."""
        if self._bus is None:
            return
        self._bus.publish(
            "agent.dispatch",
            {
                "agent": result["agent"],
                "used_skill": result["used_skill"],
                "skill_name": result.get("skill_name", ""),
                "reasoning_mode": result["reasoning_mode"],
            },
            trace_id=trace,
            source="agent_dispatcher",
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def record_skill_outcome(
        self, skill_name: str, *, success: bool, agent_role: str | None = None,
        state_snapshot: dict[str, Any] | None = None,
    ) -> None:
        """Registra el outcome real de una skill usada en un dispatch.

        WHAT: (1) delega en ``LibraryDriftManager.record_outcome`` para
        evidencia de utilidad (recuperacion + helpful/hurt); (2) escribe la
        efectividad en las colecciones de valor ``skill_effectiveness`` y
        ``agent_performance`` via ``feedback_scorer`` (Item 1,
        docs/specs/memory-optimality.md). WHY: el outcome se conoce DESPUES
        de que el agente termina (no en ``dispatch``), asi que el caller que
        ejecuta la tarea invoca este metodo para cerrar el ciclo. WHERE:
        caller de ``AgentDispatcher`` tras evaluar el resultado; ambas
        acciones son best-effort y backward-compatible (no-op si faltan
        ``drift_manager``/``_vector_store``).

        Args:
            skill_name: Nombre del skill inyectado en el dispatch.
            success: ``True`` si la trayectoria guiada por el skill fue correcta.
            agent_role: Rol del agente que ejecuto (opcional; si se provee
                tambien se escribe ``agent_performance``).
        """
        if self._drift_manager is not None:
            self._drift_manager.record_outcome(skill_name, success=success, used=True)
        self._score_skill_outcome(
            skill_name, success=success, agent_role=agent_role,
            state_snapshot=state_snapshot,
        )

    def _score_skill_outcome(
        self, skill_name: str, *, success: bool, agent_role: str | None,
        state_snapshot: dict[str, Any] | None,
    ) -> None:
        """Registra el outcome en feedback_scorer (best-effort; jamas lanza)."""
        try:
            score_outcome(
                self._vector_store, skill_name,
                success=success, agent_role=agent_role,
                state_snapshot=state_snapshot,
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "agent_dispatcher: WHAT=no se pudo registrar outcome de skill; "
                "WHY=%s; WHERE=AgentDispatcher.record_skill_outcome; skill=%s",
                exc,
                skill_name,
            )

    def _record_dispatch_telemetry(self, task_description: str, skill_context: str) -> None:
        """Registra el uso de tokens del dispatch (FR-2, best-effort).

        WHAT: atribuye tokens al rol ``agent_dispatch``: ``cached`` = tokens del
        contexto de skill (prefijo reutilizable/cacheable) e ``input`` = tokens
        de la tarea del turno. WHY: sin un call site real la telemetria de
        cache-hit no es medible. WHERE: ``dispatch`` y ``dispatch_async``.

        No hace nada si no se inyecto ``telemetry`` (backward-compatible) y
        nunca lanza: un fallo de telemetria no debe romper el despacho.

        Args:
            task_description: Tarea del turno (entrada dinamica).
            skill_context: Contenido del skill inyectado (prefijo cacheable);
                cadena vacia si no hubo match.
        """
        if self._telemetry is None:
            return
        self._emit_dispatch_usage(task_description, skill_context)

    def _emit_dispatch_usage(self, task_description: str, skill_context: str) -> None:
        """Envia el uso estimado de tokens a la telemetria (best-effort)."""
        cached = estimate_tokens(skill_context, minimum=0)
        dynamic = estimate_tokens(task_description, minimum=0)
        try:
            self._telemetry.record_usage(
                DISPATCH_TELEMETRY_ROLE,
                cached=cached,
                input=dynamic,
                output=DISPATCH_OUTPUT_TOKENS,
            )
        except (ValueError, TypeError) as exc:
            logger.warning(
                "agent_dispatcher: WHAT: no se pudo registrar telemetria: %s. "
                "WHY: conteo invalido o rol vacio. "
                "WHERE: AgentDispatcher._record_dispatch_telemetry",
                exc,
            )

    def _search_lancedb_skills(self, query: str) -> dict[str, Any] | None:
        """Search for skills in LanceDB procedural_skills collection."""
        if self._vector_store is None:
            return None

        vec = self._query_embedding(query)
        try:
            results = self._vector_store.search(
                COLLECTION_PROCEDURAL_SKILLS, vec, top_k=3
            )
        except Exception as exc:  # noqa: BLE001
            logger.warning("LanceDB skill search failed: %s", exc)
            return None

        if not results:
            return None
        return self._build_lancedb_skill(query, results[0])

    @staticmethod
    def _query_embedding(query: str) -> np.ndarray:
        """Construye el embedding determinista de 384 dims para la consulta."""
        # Build embedding for query
        dim = 384
        vec = np.zeros(dim, dtype=np.float32)
        for i, ch in enumerate(query.encode("utf-8", errors="replace")):
            idx = (i * 7 + ch) % dim
            vec[idx] += 1.0
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec

    def _build_lancedb_skill(self, query: str, best: dict[str, Any]) -> dict[str, Any] | None:
        """Convierte el mejor resultado LanceDB en dict de skill con hidden-body."""
        meta = best.get("metadata", {})
        score = best.get("score", 0.0)
        if score < self._similarity_threshold():
            return None
        skill_name = meta.get("name", "")
        skill_path = str(
            Path(str(REGISTRY_PATH)).parent / "auto" / f"{skill_name}.md"
        )
        content = self._read_skill_md(skill_path)
        inherited, inherited_ok = _resolve_inherit_meta(skill_path)
        # Hidden-body (FR-C2): combina el score vectorial con el del cuerpo.
        body = read_skill_body(skill_path)
        body_score = _body_keyword_score(body, tokenize(query))
        similarity = combine_hidden_body_score(score, body_score) if body else score

        return {
            "name": skill_name,
            "path": skill_path,
            "domain": meta.get("domain", ""),
            "agent": meta.get("agent", ""),
            "trigger": meta.get("trigger", ""),
            "content": content,
            "similarity": similarity,
            "body_score": body_score,
            "inherited": inherited,
            "inherited_ok": inherited_ok,
        }
