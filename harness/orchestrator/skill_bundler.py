"""
SkillBundler — Dynamic Agent Composition from Skill Registry.

Implementacion del patron SIGMA (Skill-Incidence Graphs, arXiv:2606.19758):
Agentes como bundles de skills reusables, compuestos dinamicamente segun la tarea.
+2.06 pts vs CARD, robusto a skill libraries no vistas (drop solo 0.96 pts).

Usage:
    bundler = SkillBundler()
    agents = bundler.compose("Desarrollar API REST en Rust con autenticacion JWT")
    # → [AgentConfig(name="builder", skills=["rust-lang", "architecture", "security-audit"]), ...]
"""


from __future__ import annotations

from dataclasses import dataclass  # noqa: F401
from pathlib import Path
from typing import Any, cast

import yaml

from harness.orchestrator.hidden_body import (
    _body_keyword_score,
    read_skill_body,
    tokenize,
)
from harness.orchestrator.keyword_match import match_keywords, normalize  # noqa: F401
from harness.orchestrator.prompt_sanitizer import sanitize_task
from harness.orchestrator.skill_bundler_data import (  # noqa: F401
    _AMBIGUITY_MARGIN,
    _LANGUAGE_SKILL_TRIGGERS,
    _NEAR_DUPLICATE_THRESHOLD,
    _SKILL_REGISTRY_PATH,
    _TASK_DOC_KEYWORDS,
    _TASK_DOC_SKILLS,
    _TASK_TEST_KEYWORDS,
    DOMAIN_KEYWORDS,
    DOMAIN_SKILLS,
    SKILL_TO_AGENT,
)
from harness.orchestrator.skill_bundler_helpers import (  # noqa: F401
    AgentConfig,
    _deduplicate_near_duplicates,
    _jaccard,
    _name_tokens,
)


class SkillBundler:
    """
    Componedor de agentes desde skills (patron SIGMA).
    
    Dado un texto de tarea, detecta el dominio, selecciona skills relevantes,
    y los agrupa en configuraciones de agentes optimas.
    """

    def __init__(self, registry_path: Path | None = None):
        """
        Args:
            registry_path: Ruta al skills_registry.yaml. Por defecto busca en .opencode/skills/.
        """
        self._registry_path = registry_path or _SKILL_REGISTRY_PATH
        self._skills: list[dict[str, Any]] = []
        self._load_registry()

    def _load_registry(self) -> None:
        """Cargar skills desde el registro YAML y resolver rutas faltantes."""
        if not self._registry_path.exists():
            return
        try:
            with open(self._registry_path, encoding="utf-8") as f:
                data = yaml.safe_load(f)
            self._skills = data.get("skills", [])
            self._resolve_missing_paths()
        except Exception:  # noqa: BLE001
            self._skills = []

    def _resolve_missing_paths(self) -> None:
        """Completa el campo ``path`` de cada skill con ``<skills>/<name>/SKILL.md``.

        WHAT: si una entrada del registry no declara ``path``, lo resuelve a
        ``.opencode/skills/<name>/SKILL.md`` cuando el archivo existe. WHY: el
        registry curado no trae ``path``, de modo que aguas abajo el ``content``
        del skill quedaba vacio. WHERE: ``SkillBundler`` y consumidores del
        registry.

        Returns:
            None. Muta ``self._skills`` in-place (agrega la clave ``path``).
        """
        skills_root = self._registry_path.parent
        for skill in self._skills:
            if skill.get("path"):
                continue
            candidate = skills_root / str(skill.get("name", "")) / "SKILL.md"
            if candidate.exists():
                skill["path"] = str(candidate)

    def detect_domain(self, task: str) -> str:
        """
        Detectar el dominio principal de una tarea por palabras clave.

        WHAT: puntua cada dominio con las keywords que matchean por frontera de
        palabra (`keyword_match`), ponderando por longitud (mas especifica = mas
        peso). WHY: el matching por substring producia falsos positivos ("api" en
        "capital", "pos" en "position", "doc" en "docker"). WHERE: coordinator y
        `compose`.

        Args:
            task: Descripcion de la tarea.

        Returns:
            Dominio detectado (web, api, data, frontend, backend, etc.), o
            "general" si ninguna keyword matchea.
        """
        scores = self._domain_keyword_scores(task)
        if not scores:
            return "general"

        return max(scores, key=lambda name: scores[name])

    def _domain_keyword_scores(self, task: str) -> dict[str, float]:
        """Puntua cada dominio por keywords de la tarea (frontera de palabra).

        WHAT: pondera por longitud de la keyword (mas especifica = mayor peso),
        igual que ``detect_domain``. WHY: un unico calculo (DRY) reutilizado por
        la deteccion y el desempate de dominios. WHERE: ``detect_domain`` y
        ``_resolve_ambiguous_domain``.

        Args:
            task: Descripcion de la tarea.

        Returns:
            Dict ``dominio -> score`` para los dominios con al menos un match.
        """
        safe_task = sanitize_task(task)
        scores: dict[str, float] = {}
        for domain, keywords in DOMAIN_KEYWORDS.items():
            matched = match_keywords(safe_task, keywords)
            if matched:
                # Palabras mas largas = mas especificas = mayor peso.
                scores[domain] = sum(len(kw) for kw in matched) / 10.0
        return scores

    def _skill_paths(self) -> dict[str, str]:
        """Mapea nombre de skill -> ruta resuelta del ``SKILL.md``.

        Returns:
            Dict ``nombre -> path`` para las skills con ``path`` no vacio.
        """
        return {
            str(skill.get("name", "")): str(skill.get("path", ""))
            for skill in self._skills
            if skill.get("path")
        }

    def _domain_body_score(self, domain: str, task: str) -> float:
        """Puntua el cuerpo de las skills candidatas de un dominio.

        Args:
            domain: Dominio cuyos candidatos se evaluan.
            task: Descripcion de la tarea.

        Returns:
            Promedio de ``matches/keywords`` sobre los cuerpos de las skills
            del dominio (``0.0`` si no hay candidatas).
        """
        skills = DOMAIN_SKILLS.get(domain, ())
        if not skills:
            return 0.0
        paths = self._skill_paths()
        task_words = tokenize(task)
        total = sum(
            _body_keyword_score(read_skill_body(paths.get(name, "")), task_words)
            for name in skills
        )
        return total / len(skills)

    def _resolve_ambiguous_domain(self, domain: str, task: str) -> str:
        """Desempata dominios cercanos leyendo el cuerpo de los candidatos.

        WHAT: si los dos dominios con mayor score keyword estan a menos de
        ``_AMBIGUITY_MARGIN`` (relativo) y ``domain`` es uno de ellos, elige el
        de mayor puntaje de cuerpo (hidden-body). WHY: la metadata es
        asimetrica; el cuerpo desambigua dominios que empatan por keywords.
        WHERE: ``select_skills``.

        Args:
            domain: Dominio recibido (candidato al desempate).
            task: Descripcion de la tarea.

        Returns:
            El dominio recibido, o el otro dominio del empate si su cuerpo
            matchea mejor la tarea (empate de cuerpos conserva ``domain``).
        """
        scores = self._domain_keyword_scores(task)
        if len(scores) < 2:
            return domain
        ranked = sorted(scores.items(), key=lambda kv: -kv[1])
        (first, first_score), (second, second_score) = ranked[0], ranked[1]
        if first_score <= 0 or second_score < first_score * _AMBIGUITY_MARGIN:
            return domain
        if domain not in (first, second):
            return domain
        if self._domain_body_score(second, task) > self._domain_body_score(first, task):
            return second
        return domain

    def select_skills(self, domain: str, task: str | None = None) -> list[str]:
        """
        Seleccionar skills relevantes para un dominio.

        WHAT: parte de las skills curadas del dominio y agrega las de testing y
        documentacion solo si la tarea las menciona como palabra completa
        (`keyword_match`), preservando el orden determinista y sin duplicados.
        WHY: el filtro por substring inyectaba skills de documentacion ante
        "docker" ("doc" es substring de "docker").

        ABSTENCION: un dominio desconocido devuelve ``[]`` en lugar de fabricar la
        lista "general"; el dominio explicito "general" sigue siendo un mapeo
        curado valido.

        HIDDEN-BODY (FR-C2): con ``task``, si el dominio es ambiguo (empate
        cercano con otro) se desempata leyendo el cuerpo de los candidatos.

        Args:
            domain: Dominio detectado.
            task: Tarea opcional para filtrado adicional y desempate.

        Returns:
            Lista de skills ordenadas; ``[]`` si el dominio es desconocido
            (contrato de abstencion).
        """
        if domain not in DOMAIN_SKILLS:
            return []

        if task:
            domain = self._resolve_ambiguous_domain(domain, task)

        skills = list(DOMAIN_SKILLS.get(domain, ()))
        if not skills:
            return []

        if task:
            # Filtro por lenguaje/framework: una skill de Rust no aplica a una
            # tarea Python (falso positivo del mapeo curado por dominio).
            skills = [
                skill
                for skill in skills
                if skill not in _LANGUAGE_SKILL_TRIGGERS
                or match_keywords(task, _LANGUAGE_SKILL_TRIGGERS[skill])
            ]
            if match_keywords(task, _TASK_TEST_KEYWORDS) and "security-audit" not in skills:
                skills.append("security-audit")
            if match_keywords(task, _TASK_DOC_KEYWORDS):
                for skill in _TASK_DOC_SKILLS:
                    if skill not in skills:
                        skills.append(skill)

        return _deduplicate_near_duplicates(skills)

    def skill_for_agent(self, agent: str) -> str | None:
        """Devuelve la skill homonima del agente si existe en el registry.

        Args:
            agent: Rol del agente elegido (p. ej. ``"evolve"``).

        Returns:
            Nombre de la skill si el registry la declara; ``None`` si no.
        """
        names = {str(skill.get("name", "")) for skill in self._skills}
        return agent if agent in names else None

    def compose(
        self,
        task: str,
        available_agents: list[str] | None = None,
    ) -> list[AgentConfig]:
        """
        Componer configuraciones de agentes desde una descripcion de tarea.

        Implementa el patron SIGMA: predice una matriz de incidencia
        skills-agentes y compone bundles de skills para cada agente.

        Args:
            task: Descripcion de la tarea a realizar.
            available_agents: Agentes disponibles (default: builder, scientist, guardian, evolve).

        Returns:
            Lista de AgentConfig con agentes compuestos y sus skills asignados.
        """
        if available_agents is None:
            available_agents = ["builder", "scientist", "guardian", "evolve"]

        domain = self.detect_domain(task)
        selected_skills = self.select_skills(domain, task)

        # Construir matriz de incidencia skills → agentes
        agent_bundles: dict[str, list[str]] = {a: [] for a in available_agents}
        for skill in selected_skills:
            primary_agent = SKILL_TO_AGENT.get(skill)
            if primary_agent and primary_agent in agent_bundles:
                agent_bundles[primary_agent].append(skill)

        # Crear configs solo para agentes con skills asignados
        configs = []
        for agent, skills in agent_bundles.items():
            if not skills:
                # Asignar skill generico segun el agente
                default_skills = {
                    "builder": ["rust-lang"],
                    "scientist": ["architecture"],
                    "guardian": ["security-audit"],
                    "evolve": [],
                }
                skills = default_skills.get(agent, [])
            
            lead = skills[0] if skills else ""
            configs.append(AgentConfig(
                name=agent,
                lead_skill=lead,
                bundled_skills=skills,
                domain=domain,
            ))

        return configs

    def get_skill_description(self, skill_name: str) -> str:
        """Obtener descripcion de un skill desde el registry."""
        for s in self._skills:
            if s.get("name") == skill_name:
                return cast(str, s.get("description", ""))
        return ""

    def list_skills(self) -> list[str]:
        """Listar todos los skills disponibles sin near-duplicates."""
        names = [s.get("name", "") for s in self._skills]
        return _deduplicate_near_duplicates(names)

    def list_domains(self) -> list[str]:
        """Listar todos los dominios soportados."""
        return list(DOMAIN_SKILLS.keys())
