"""Worktable — Debate multi-agente sobre calidad de software (core).

Submodulo del paquete :mod:`harness.orchestrator.worktable`.

Contiene la clase ``Worktable`` (moderador del debate), extraida de forma
mecanica desde ``worktable.py`` (regla AGR: archivos < 500 lineas).
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from harness.orchestrator.skill_bundler import SkillBundler

from .creative import CreativeWorktable
from .models import AgentPosition, Compendium, DebateRound
from .profiles import AGENT_PROFILES

logger = logging.getLogger(__name__)


def _resolve_participants(agents: list[str] | None) -> list[str]:
    """Devuelve los agentes validos (todos si ``agents`` es ``None``)."""
    if agents is None:
        return list(AGENT_PROFILES.keys())
    return [a for a in agents if a in AGENT_PROFILES]


#: Palabras clave que identifican un tema de software.
_SOFTWARE_KEYWORDS = (
    "software", "api", "web", "app", "codigo", "code", "rust", "python",
    "javascript", "typescript", "frontend", "backend", "database", "arquitectura",
    "architecture", "testing", "test", "devops", "deploy", "microservicio",
    "microservice", "algoritmo", "algorithm", "sistema", "system",
)


def _is_software_topic(topic: str) -> bool:
    """Detecta si el tema pertenece al dominio de software por palabras clave."""
    topic_lower = topic.lower()
    return any(kw in topic_lower for kw in _SOFTWARE_KEYWORDS)


def _classic_profiles(
    available_agents: list[str] | None,
) -> list[dict[str, Any]]:
    """Devuelve perfiles clasicos de AGENT_PROFILES filtrados por disponibilidad."""
    if available_agents:
        return [
            {**AGENT_PROFILES[a], "agent_name": a}
            for a in available_agents if a in AGENT_PROFILES
        ]
    return [
        {**p, "agent_name": name}
        for name, p in AGENT_PROFILES.items()
    ]


def _profile_from_config(config: Any) -> dict[str, Any]:
    """Convierte un config de SkillBundler a perfil de agente de Worktable."""
    skills_str = ", ".join(config.bundled_skills[:3])
    return {
        "agent_name": config.name,
        "name": config.name.capitalize(),
        "abbr": config.name[:4].upper(),
        "description": f"{config.name} con skills: {skills_str}",
        "bias": f"Especializado en {config.domain} via {config.lead_skill}",
        "questions": [
            f"Como {config.name}, cual es tu enfoque?",
            f"Que skills ({skills_str}) aplicas?",
        ],
    }


def _bundled_profiles(
    topic: str, available_agents: list[str] | None
) -> list[dict[str, Any]]:
    """Compone perfiles de agente desde skills usando SkillBundler."""
    bundler = SkillBundler()
    configs = bundler.compose(topic, available_agents=available_agents or [
        "coordinator", "builder", "scientist", "guardian", "evolve",
    ])
    return [_profile_from_config(config) for config in configs]


class Worktable:
    """
    Mesa de Trabajo — Debate multi-agente sobre calidad de software.

    Organiza un torneo de debate entre N agentes especializados
    para llegar a un compendio sobre un tema de software.

    Usage:
        wt = Worktable()
        compendio = wt.debate(
            topic="Disenar API REST para pagos",
            agents=["soc", "coupling", "security", "scalability"],
            rounds=2,
        )
        print(compendio.summary)
    """

    def __init__(self, dispatch_fn: Callable | None = None) -> None:
        """
        Args:
            dispatch_fn: Funcion para obtener respuestas de agentes.
                Si es None, usa respuestas simuladas (modo offline).
        """
        self._dispatch = dispatch_fn or self._mock_dispatch
        self._positions: dict[str, AgentPosition] = {}
        self._round = 0
        self._log: list[dict[str, Any]] = []

    def compose_agents(
        self,
        topic: str,
        available_agents: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Componer agentes dinamicamente usando SkillBundler (SIGMA pattern).

        Para temas NO relacionados con software, usa los 13 perfiles clasicos.
        Para temas de software, compone agentes desde skills del registry.

        Args:
            topic: Tema del debate.
            available_agents: Agentes disponibles para componer.

        Returns:
            Lista de perfiles de agente compuestos.
        """
        if not _is_software_topic(topic):
            return _classic_profiles(available_agents)
        return _bundled_profiles(topic, available_agents)

    def _resolve_bundler_agents(
        self, topic: str, agents: list[str] | None
    ) -> list[str] | None:
        """Compone agentes con SkillBundler y registra perfiles faltantes."""
        bundle_agents = self.compose_agents(topic, agents)
        valid_agents = [
            a["agent_name"] for a in bundle_agents if a["agent_name"] in AGENT_PROFILES
        ]
        for ba in bundle_agents:
            aname = ba["agent_name"]
            if aname not in AGENT_PROFILES:
                AGENT_PROFILES[aname] = {
                    "name": ba.get("name", aname),
                    "abbr": ba.get("abbr", aname[:4].upper()),
                    "description": ba.get("description", ""),
                    "bias": ba.get("bias", ""),
                    "questions": ba.get("questions", []),
                }
        return valid_agents or agents

    def _run_opening_round(self, topic: str, agents: list[str]) -> None:
        """Ejecuta la ronda 1 (postura inicial) de cada agente."""
        self._round = 1
        logger.info(f"--- Ronda {self._round}: Postura Inicial ---")
        for agent in agents:
            response = self._dispatch(
                agent=agent, topic=topic, round_type=DebateRound.OPENING,
                profile=AGENT_PROFILES[agent], positions=self._positions,
            )
            self._positions[agent].arguments = response.get("arguments", [])
            self._positions[agent].stance = response.get("stance", "neutral")
            self._log.append({
                "round": 1, "agent": agent, "type": "opening", "content": response,
            })

    def _run_critique_round(self, topic: str, agents: list[str]) -> None:
        """Ejecuta la ronda 2 (critica cruzada) de cada agente."""
        self._round = 2
        logger.info(f"--- Ronda {self._round}: Critica Cruzada ---")
        for agent in agents:
            other_agents = [a for a in agents if a != agent]
            response = self._dispatch(
                agent=agent, topic=topic, round_type=DebateRound.CRITIQUE,
                profile=AGENT_PROFILES[agent], positions=self._positions,
                other_agents=other_agents,
            )
            self._positions[agent].concerns = response.get("concerns", [])
            self._log.append({
                "round": 2, "agent": agent, "type": "critique", "content": response,
            })

    def _run_refinement_round(self, topic: str, agents: list[str]) -> None:
        """Ejecuta la ronda 3 (refinamiento y voto) de cada agente."""
        self._round = 3
        logger.info(f"--- Ronda {self._round}: Refinamiento ---")
        for agent in agents:
            response = self._dispatch(
                agent=agent, topic=topic, round_type=DebateRound.REFINEMENT,
                profile=AGENT_PROFILES[agent], positions=self._positions,
            )
            pos = self._positions[agent]
            pos.arguments = response.get("arguments", pos.arguments)
            pos.vote = response.get("vote", "abstencion")
            self._log.append({
                "round": 3, "agent": agent, "type": "refinement", "content": response,
            })

    def debate(
        self,
        topic: str,
        agents: list[str] | None = None,
        rounds: int = 3,
        use_bundler: bool = False,
        creative_mode: bool = False,
    ) -> Compendium:
        """Ejecutar un debate completo sobre un tema."""
        if creative_mode:
            return self._creative_debate(topic, agents)
        if use_bundler:
            agents = self._resolve_bundler_agents(topic, agents)
        agents = _resolve_participants(agents)
        if not agents:
            logger.warning("No valid agents provided")
            return Compendium()
        logger.info(f"Worktable debate iniciado: {topic}")
        logger.info(f"Participantes: {', '.join(agents)}")
        self._positions = {a: AgentPosition(agent_name=a) for a in agents}
        self._log = []
        self._round = 0
        self._run_opening_round(topic, agents)
        if rounds >= 2:
            self._run_critique_round(topic, agents)
        if rounds >= 3:
            self._run_refinement_round(topic, agents)
        return self._generate_compendium(topic, agents)

    def _summarize_positions(
        self, agents: list[str]
    ) -> tuple[list[str], list[dict[str, Any]], list[str]]:
        """Agrega acuerdos, trade-offs y recomendaciones desde las posiciones."""
        agreements: set[str] = set()
        trade_offs: list[dict[str, Any]] = []
        recommendations: list[str] = []
        for agent in agents:
            pos = self._positions[agent]
            if pos.vote == "aceptar":
                agreements.add(f"{AGENT_PROFILES[agent]['abbr']}: acepta")
            elif pos.vote == "rechazar":
                recommendations.append(
                    f"{AGENT_PROFILES[agent]['name']} recomienda rechazar "
                    f"por: {'; '.join(pos.concerns[:2])}"
                )
            # Identificar trade-offs
            for concern in pos.concerns[:3]:
                trade_offs.append({
                    "from": AGENT_PROFILES[agent]['abbr'],
                    "concern": concern,
                })
        return list(agreements), trade_offs, recommendations

    def _compendium_summary(
        self,
        topic: str,
        agents: list[str],
        trade_off_count: int,
        recommendations: list[str],
    ) -> str:
        """Genera el summary del compendio segun el balance de votos."""
        accept_count = sum(1 for a in agents if self._positions[a].vote == "aceptar")
        reject_count = sum(1 for a in agents if self._positions[a].vote == "rechazar")
        total = len(agents)
        if accept_count > total * 0.6:
            return (
                f"COMPENDIO APROBADO: {accept_count}/{total} agentes aceptan "
                f"la propuesta para '{topic}'. "
                f"Se identificaron {trade_off_count} trade-offs y "
                f"{len(recommendations)} recomendaciones de mejora."
            )
        if reject_count > total * 0.6:
            return (
                f"COMPENDIO RECHAZADO: {reject_count}/{total} agentes rechazan "
                f"la propuesta para '{topic}'. "
                f"Se requiere rediseno considerando: "
                f"{'; '.join(r[:50] for r in recommendations[:3])}"
            )
        return (
            f"COMPENDIO EN DISCUSION: {accept_count}/{total} aceptan, "
            f"{reject_count}/{total} rechazan. "
            f"Se requieren mas iteraciones para alcanzar consenso."
        )

    def _generate_compendium(
        self,
        topic: str,
        agents: list[str],
    ) -> Compendium:
        """Generar compendio final a partir de las posiciones de los agentes."""
        comp = Compendium(
            participants=list(agents),
            rounds=self._round,
        )
        agreements, trade_offs, recommendations = self._summarize_positions(agents)
        comp.agreements = agreements
        comp.trade_offs = trade_offs[:5]
        comp.recommendations = recommendations
        comp.summary = self._compendium_summary(
            topic, agents, len(trade_offs), recommendations
        )
        return comp

    def _creative_debate(self, topic: str, agents: list[str] | None = None) -> Compendium:
        """
        Debate en modo creativo usando pipeline divergente→convergente (ReDNA).

        Args:
            topic: Tema para el debate creativo.
            agents: Agentes participantes.

        Returns:
            Compendium con la propuesta integrada.
        """
        cw = CreativeWorktable()

        # Fase divergente: ideas libres
        ideas = cw.divergent_phase(topic, agents)

        # Fase convergente: seleccion bajo restricciones
        selected = cw.convergent_phase(ideas,
            constraints=["debe ser innovador", "debe ser factible"])
        # Fase de integracion
        proposal = cw.integration_phase(selected)

        return Compendium(
            summary=proposal,
            agreements=[f"{len(selected)} ideas seleccionadas de {len(ideas)} generadas"],
            trade_offs=[{"from": "Creatividad", "concern": "Novedad vs Factibilidad"}],
            recommendations=["Ejecutar segunda iteracion si es necesario"],
            participants=list({i.agent for i in ideas}),
            rounds=3,
        )

    def _mock_opening(self, topic: str, profile: dict[str, Any]) -> dict[str, Any]:
        """Respuesta simulada para la ronda OPENING."""
        bias = profile.get("bias", "")
        questions = profile.get("questions", [])
        return {
            "stance": "a favor" if len(topic) % 2 == 0 else "en contra",
            "arguments": [
                f"Desde {profile['abbr']}: {questions[0] if questions else 'Analisis requerido'}",
                f"Recomiendo: {bias[:100]}",
            ],
        }

    def _mock_critique(
        self, profile: dict[str, Any], other_agents: list[str] | None
    ) -> dict[str, Any]:
        """Respuesta simulada para la ronda CRITIQUE."""
        concerns = []
        if other_agents:
            for other in other_agents[:2]:
                other_profile = AGENT_PROFILES.get(other, {})
                concerns.append(
                    f"Preocupacion sobre {other_profile.get('abbr', other)}: "
                    f"su enfoque podria comprometer {profile['abbr']}"
                )
        return {"concerns": concerns}

    def _mock_refinement(
        self, agent: str, topic: str, profile: dict[str, Any]
    ) -> dict[str, Any]:
        """Respuesta simulada para la ronda REFINEMENT."""
        return {
            "arguments": [f"{profile['abbr']}: Propuesta refinada para {topic[:50]}"],
            "vote": "aceptar" if len(agent) % 2 == 0 else "rechazar",
        }

    def _mock_dispatch(
        self,
        agent: str,
        topic: str,
        round_type: DebateRound,
        profile: dict[str, Any],
        positions: dict[str, AgentPosition] | None = None,
        other_agents: list[str] | None = None,
    ) -> dict[str, Any]:
        """Dispatch simulado para modo offline."""
        if round_type == DebateRound.OPENING:
            return self._mock_opening(topic, profile)
        if round_type == DebateRound.CRITIQUE:
            return self._mock_critique(profile, other_agents)
        return self._mock_refinement(agent, topic, profile)

    def get_log(self) -> list[dict[str, Any]]:
        """
        Obtener el log completo del debate.

        Returns:
            Copia del log interno para evitar mutacion externa.
        """
        return list(self._log)

    def get_positions(self) -> dict[str, AgentPosition]:
        """Obtener posiciones actuales de los agentes."""
        return self._positions
