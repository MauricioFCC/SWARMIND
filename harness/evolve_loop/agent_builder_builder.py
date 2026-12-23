"""Mixin de construccion de agentes desde la cognition store.

WHAT: metodos de ``AgentBuilder`` que detectan dominios y escriben perfiles.
WHY: separar la construccion de la fachada y mantener hooks parcheables.
WHERE: heredado por ``AgentBuilder`` en ``agent_builder``.
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

import numpy as np

from harness.evolve_loop.agent_builder_support import (
    COGNITION_COLLECTION,
    MIN_AVG_SCORE,
    MIN_SUCCESSFUL_TASKS,
    _extract_tags_and_triggers,
    _is_outside_window,
    _render_profile,
)

logger = logging.getLogger("harness.evolve_loop.agent_builder")


class _AgentBuilderMixin:
    """Construccion y persistencia de perfiles de agentes auto-generados."""

    _store: Any
    _stats: dict[str, Any]

    if TYPE_CHECKING:
        def _agents_dir(self) -> Path: ...

        def _embedding_dim(self) -> int: ...

    def build_agents_from_cognition(self) -> list[str]:
        """
        Escanea cognition store y crea agentes para dominios recurrentes.
        
        Returns:
            Lista de nombres de agentes creados.
        """
        os.makedirs(str(self._agents_dir()), exist_ok=True)

        # 1. Obtener lessons agrupables
        lessons = self._fetch_lessons()
        if not lessons:
            logger.info("No cognition lessons found to build agents from.")
            return []

        # 2. Agrupar por dominio
        domains = self._group_by_domain(lessons)
        self._stats["candidates_found"] = len(domains)

        # 3. Crear agente para cada dominio que cumpla thresholds
        created = self._build_domain_agents(domains)
        self._log_build_summary(created, len(domains))
        return created

    def _build_domain_agents(
        self, domains: dict[str, list[dict[str, Any]]]
    ) -> list[str]:
        """Crea perfiles para los dominios que cumplen los thresholds.

        Args:
            domains: Lecciones agrupadas por dominio base.

        Returns:
            Lista de nombres de agentes creados.
        """
        created: list[str] = []
        for domain, domain_lessons in domains.items():
            avg_score = self._domain_avg_score(domain_lessons)
            if avg_score is None:
                continue
            agent_name = self._create_agent_profile(domain, domain_lessons, avg_score)
            if agent_name:
                created.append(agent_name)
                self._stats["agents_created"] += 1
        return created

    def _domain_avg_score(self, lessons: list[dict[str, Any]]) -> float | None:
        """Calcula el score promedio si el dominio cumple los thresholds.

        Args:
            lessons: Lecciones del dominio a evaluar.

        Returns:
            Score promedio, o None si el dominio no califica para un agente.
        """
        if len(lessons) < MIN_SUCCESSFUL_TASKS:
            return None
        avg_score = sum(
            lesson.get("metrics", {}).get("overall_score", 0)
            for lesson in lessons
        ) / len(lessons)
        if avg_score < MIN_AVG_SCORE:
            return None
        return cast(float, avg_score)

    @staticmethod
    def _log_build_summary(created: list[str], domain_count: int) -> None:
        """Registra el resultado de la construccion de agentes.

        Args:
            created: Nombres de agentes creados.
            domain_count: Numero de dominios candidatos evaluados.
        """
        if created:
            logger.info(
                "Built %d agent(s) from cognition: %s",
                len(created), ", ".join(created),
            )
        else:
            logger.info(
                "No new agents built (%d candidates, avg_score<%.2f or n<%d)",
                domain_count, MIN_AVG_SCORE, MIN_SUCCESSFUL_TASKS,
            )

    def _fetch_lessons(self) -> list[dict[str, Any]]:
        """Obtiene lessons recientes de la cognition store."""
        try:
            dummy = np.zeros(self._embedding_dim(), dtype=np.float32)
            results = self._store.search(
                COGNITION_COLLECTION, dummy, top_k=200
            )
            lessons = []
            for r in results:
                meta = r.get("metadata", {})
                if isinstance(meta, str):
                    import json
                    try:
                        meta = json.loads(meta)
                    except (json.JSONDecodeError, TypeError):
                        meta = {}
                metrics = meta.get("metrics", {})
                if isinstance(metrics, str):
                    try:
                        metrics = json.loads(metrics)
                    except (json.JSONDecodeError, TypeError):
                        metrics = {}
                meta["metrics"] = metrics
                lessons.append(meta)
            return cast(list[dict[str, Any]], lessons)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Failed to fetch cognition lessons: %s", exc)
            return []

    @staticmethod
    def _group_by_domain(
        lessons: list[dict[str, Any]],
    ) -> dict[str, list[dict[str, Any]]]:
        """Agrupa lessons por dominio.

        Args:
            lessons: Lista de dicts de lecciones con key 'domain'
                (ej. "trading.ml") y 'created_at' opcional.

        Returns:
            Dict {dominio_base: [lessons]} filtrando las fuera de
            la ventana de tiempo (SCORE_WINDOW_DAYS).
        """
        groups: dict[str, list[dict[str, Any]]] = {}
        for lesson in lessons:
            if _is_outside_window(lesson.get("created_at", "")):
                continue  # saltar lessons viejas
            domain = lesson.get("domain", "general")
            # Extraer dominio base (antes del primer .)
            base_domain = domain.split(".")[0] if "." in domain else domain
            groups.setdefault(base_domain, []).append(lesson)
        return groups

    def _create_agent_profile(
        self, domain: str, lessons: list[dict[str, Any]], avg_score: float
    ) -> str | None:
        """
        Crea un perfil de agente .md en .opencode/agents/auto/.
        
        El perfil incluye:
          - Triggers inferidos de las lessons
          - Capacidades derivadas de los tags
          - Descripcion basada en el dominio
        """
        slug = self._agent_slug(domain, len(lessons))
        capabilities, triggers = _extract_tags_and_triggers(lessons, domain)
        description = self._agent_description(domain, lessons, capabilities, avg_score)
        profile_content = _render_profile(
            agent_name=slug, domain=domain, capabilities=capabilities,
            triggers=triggers, description=description,
        )
        return self._write_profile(slug, profile_content, len(lessons), avg_score)

    @staticmethod
    def _agent_slug(domain: str, lesson_count: int) -> str:
        """Genera el slug del agente a partir del dominio.

        Args:
            domain: Dominio base del agente.
            lesson_count: Numero de lecciones (fallback de nombre).

        Returns:
            Slug normalizado de hasta 40 caracteres.
        """
        slug = re.sub(r"[^a-z0-9]+", "-", domain.lower()).strip("-")[:40]
        return slug or f"auto-agent-{lesson_count}"

    @staticmethod
    def _agent_description(
        domain: str,
        lessons: list[dict[str, Any]],
        capabilities: list[str],
        avg_score: float,
    ) -> str:
        """Construye la descripcion legible del agente.

        Args:
            domain: Dominio del agente.
            lessons: Lecciones que originaron el agente.
            capabilities: Capacidades detectadas.
            avg_score: Score promedio del dominio.

        Returns:
            Descripcion textual auto-generada del agente.
        """
        return (
            f"Auto-generado desde {len(lessons)} tareas exitosas "
            f"en dominio '{domain}' (score: {avg_score:.2f}). "
            f"Especialista en {', '.join(capabilities[:3])}."
        )

    def _write_profile(
        self, agent_name: str, profile_content: str, lesson_count: int, avg_score: float
    ) -> str | None:
        """Escribe el perfil en disco y registra el resultado.

        Args:
            agent_name: Nombre/slug del agente.
            profile_content: Contenido markdown del perfil.
            lesson_count: Numero de lecciones que originaron el agente.
            avg_score: Score promedio del dominio.

        Returns:
            Nombre del agente si se escribio, None si fallo.
        """
        agents_dir = self._agents_dir()
        filepath = agents_dir / f"{agent_name}.md"
        try:
            filepath.write_text(profile_content, encoding="utf-8")
            logger.info(
                "Created agent profile: %s (%d lessons, score=%.2f)",
                filepath.relative_to(agents_dir.parent.parent.parent),
                lesson_count, avg_score,
            )
            return agent_name
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to write agent profile %s: %s", filepath, exc)
            self._stats["errors"] += 1
            return None

    def get_stats(self) -> dict[str, Any]:
        """Return builder statistics."""
        return dict(self._stats)
