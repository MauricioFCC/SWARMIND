"""Delegation engine with UNIVERSAL auto-routing.

CONSOLIDACIÓN: 21 agentes especializados → 5 roles universales:
  - @coordinator (entry point, auto-detecta y delega)
  - @builder     (toda implementación: Rust, Go, Python, Web, Mobile, Trading, Infra)
  - @scientist   (investigación, papers, AI/ML, arquitectura, patrones)
  - @guardian    (calidad, seguridad, riesgo, docs, operaciones)
  - @evolve      (auto-mejora del sistema)

No requiere @: si escribes "implementa una API en Rust", se detecta
automáticamente y se enruta a @builder. El @ solo es necesario si
quieres forzar un rol específico.

REFACTOR: Reemplaza ~200 líneas de mappings hardcodeados con
descubrimiento recursivo de agentes desde .opencode/agents/*.md.
Ver agent_discovery.py para el patrón recursivo aplicado.
"""


from __future__ import annotations

import difflib
import hashlib  # noqa: F401
import logging
import re
import sys
from pathlib import Path
from typing import Any, cast

from harness.orchestrator.agent_discovery import (
    build_intent_map,
    discover_agents_recursive,
    get_all_capabilities,
)
from harness.orchestrator.agent_discovery import (
    get_agent_for_domain as discovery_get_agent_for_domain,
)
from harness.orchestrator.agent_discovery import (
    list_agents as discovery_list_agents,
)
from harness.orchestrator.agent_discovery import (
    resolve_agent_name as discovery_resolve_agent_name,
)
from harness.orchestrator.decision_trace import (
    DecisionRecord,
    DecisionTrace,
    default_trace,
)
from harness.orchestrator.delegation_engine_support import (  # noqa: F401
    _GUARDIAN_SPLIT_WORDS,
    _NEGATION_RE,
    _PHRASE_TRIGGERS,
    _ROLE_PREFIXES,
    _WORD_TRIGGERS,
    HAS_YAML,
    _find_routing_rules_path,
    _is_negated,
    _is_whole_word,
    _load_yaml_rules,
    _sanitize_message,
    _strip_role_lines,
    _task_id,
)
from harness.orchestrator.delegation_plan_mixin import _DelegationPlanMixin
from harness.orchestrator.keyword_match import contains_word
from harness.orchestrator.prompt_sanitizer import sanitize_task  # noqa: F401
from harness.orchestrator.task_manager import TaskManager
from harness.orchestrator.task_planner import TaskPlan  # noqa: F401

if HAS_YAML:
    import yaml  # noqa: F401

logger = logging.getLogger(__name__)


class DelegationEngine(_DelegationPlanMixin):
    """Maps tasks and messages to the appropriate agent role.

    Loads routing rules from .opencode/config/routing_rules.yaml and
    integrates with the Router v2 logic when available.

    Los agentes se descubren RECURSIVAMENTE desde .opencode/agents/*.md
    en lugar de usar mappings hardcodeados.
    """

    def __init__(
        self,
        task_manager: TaskManager | None = None,
        trace: DecisionTrace | None = None,
    ) -> None:
        """Inicializa la instancia de la clase.

        Descubre agentes recursivamente, carga reglas YAML como override y
        cablea el sink de trazabilidad de decisiones.

        Args:
            task_manager: Gestor de tareas opcional.
            trace: Trace de decisiones a usar. Si es None, usa el trace global
                compartido (``default_trace()``).
        """
        self._task_manager: TaskManager | None = task_manager
        self._trace: DecisionTrace = trace if trace is not None else default_trace()
        self._routing_rules: dict[str, Any] = {}

        # Descubrimiento recursivo de agentes (reemplaza ~200 líneas de dicts)
        self._agents = discover_agents_recursive()
        self._intent_map: dict[str, str] = build_intent_map(self._agents)
        self._capabilities: dict[str, list[str]] = get_all_capabilities(self._agents)
        self._router_v2: Any = None

        self._load_config()
        self._try_import_router_v2()

    def _load_config(self) -> None:
        """Carga reglas YAML como override sobre el descubrimiento recursivo.

        Las reglas del YAML tienen prioridad sobre los triggers inferidos
        de los archivos .md.
        """
        rules_path = _find_routing_rules_path()
        if not rules_path:
            return
        data = _load_yaml_rules(rules_path)
        if not data:
            return
        self._routing_rules = data
        routing = data.get("routing_rules", data)
        if not isinstance(routing, dict):
            return
        self._apply_intent_rules(routing)
        self._apply_domain_routes(routing)
        self._apply_departments(data.get("departments", {}))

    def _apply_intent_rules(self, routing: dict[str, Any]) -> None:
        """Aplica reglas YAML de intent_routing al intent_map.

        Args:
            routing: Bloque routing_rules ya parseado.
        """
        for rule in routing.get("intent_routing", []):
            agent = rule.get("target_agent", "")
            for kw in rule.get("keywords", []):
                self._intent_map[kw.lower()] = agent

    def _apply_domain_routes(self, routing: dict[str, Any]) -> None:
        """Aplica reglas YAML de domain_routes al intent_map.

        Args:
            routing: Bloque routing_rules ya parseado.
        """
        for route in routing.get("domain_routes", []):
            domain = route.get("domain", "")
            agents = route.get("agents", [])
            if agents:
                self._intent_map[f"__domain_{domain}"] = agents[0]

    def _apply_departments(self, departments: dict[str, Any]) -> None:
        """Registra capacidades de departamentos (head y miembros).

        Args:
            departments: Mapa nombre -> info de departamento del YAML.
        """
        for dept_info in departments.values():
            head = dept_info.get("head", "")
            funciones = dept_info.get("funciones", [])
            if head and funciones:
                self._extend_capabilities(head, funciones, create=True)
            for miembro in dept_info.get("miembros", []):
                if miembro in self._capabilities:
                    self._extend_capabilities(miembro, funciones)

    def _extend_capabilities(
        self, agent: str, funciones: list[str], *, create: bool = False
    ) -> None:
        """Agrega slugs normalizados de funciones a las capacidades del agente.

        Args:
            agent: Nombre del agente (head o miembro).
            funciones: Funciones departamentales a normalizar.
            create: True para crear la lista si el agente no existe.
        """
        if create and agent not in self._capabilities:
            self._capabilities[agent] = []
        for func in funciones:
            slug = _slugify_func(func)
            if slug not in self._capabilities[agent]:
                self._capabilities[agent].append(slug)

    def _try_import_router_v2(self) -> None:
        try:
            from opencode.core import router_v2
            self._router_v2 = router_v2
        except ImportError:
            sys.path.insert(1, str(Path(__file__).resolve().parent.parent.parent))
            try:
                from opencode.core import router_v2
                self._router_v2 = router_v2
            except ImportError as exc:
                logger.debug(
                    "delegation_engine: router_v2 no importable (%s); se usa router interno",
                    exc,
                )

    def delegate(self, task: Any) -> str:
        """Assign a task to the most appropriate agent based on its content.

        Args:
            task: A Task object (or dict-like) with at least title and description.

        Returns:
            The agent name (string) that the task was delegated to.
        """
        title = ""
        description = ""
        if hasattr(task, "to_dict"):
            data = task.to_dict()
            title = data.get("title", "")
            description = data.get("description", "")
        elif isinstance(task, dict):
            title = task.get("title", "")
            description = task.get("description", "")
        else:
            title = getattr(task, "title", "")
            description = getattr(task, "description", "")

        combined = f"{title} {description}".lower()

        agent = self._match_intent(combined)
        if agent:
            return agent

        return "coordinator"

    def _match_intent(self, text: str) -> str:
        """Match por keyword con frontera de palabra (mas especifico = mayor peso).

        Sanea el texto con ``_sanitize_message`` antes de puntuar para que una
        inyeccion de prompt no dirija la eleccion. Usa
        ``keyword_match.contains_word`` para evitar falsos positivos por
        substring (`"go"` en `"good"`, `"ai"` en `"email"`, `"test"` en
        `"latest"`), ponderando por longitud de la keyword.
        """
        clean = _sanitize_message(text)
        scores: dict[str, float] = {}
        for keyword, agent in self._intent_map.items():
            if contains_word(clean, keyword):
                # Mas larga la keyword = mas especifica = mas peso
                weight = len(keyword) / max(len(clean), 1)
                scores[agent] = scores.get(agent, 0.0) + weight
        if scores:
            return max(scores, key=lambda name: scores[name])
        return ""

    def _score_message(self, text: str) -> dict[str, float]:
        """Puntua un mensaje (ya saneado y en minusculas) por agente.

        Normaliza guiones (``micro-servicio`` == ``microservicio``), ignora
        triggers negados ("no toques el test") y tolera typos en tokens largos
        (``segurida`` -> ``seguridad``) con `difflib`.

        Args:
            text: Mensaje saneado y normalizado a minusculas.

        Returns:
            Mapa agente -> score acumulado. Siempre incluye "coordinator".
        """
        scores: dict[str, float] = {"coordinator": 0.0}
        flattened = text.replace("-", "")
        self._add_phrase_scores(text, flattened, scores)
        self._add_word_scores(text, flattened, scores)
        for word in _GUARDIAN_SPLIT_WORDS:
            if word in flattened.split() and not _is_negated(text, word):
                scores["guardian"] = scores.get("guardian", 0.0) + len(word)
        if " test " in " " + flattened + " " and not _is_negated(text, "test"):
            scores["guardian"] = scores.get("guardian", 0.0) + 4
        self._score_typos(text, scores)
        return scores

    def _add_phrase_scores(
        self, text: str, flattened: str, scores: dict[str, float]
    ) -> None:
        """Suma scores por triggers de frase no negados.

        Args:
            text: Mensaje normalizado.
            flattened: Texto sin guiones.
            scores: Mapa de scores a mutar.
        """
        for agent, patterns in _PHRASE_TRIGGERS.items():
            for pat in patterns:
                normalized = pat.replace("-", "")
                if normalized in flattened and not _is_negated(text, pat.split()[0]):
                    scores[agent] = scores.get(agent, 0.0) + len(pat) * 2

    def _add_word_scores(
        self, text: str, flattened: str, scores: dict[str, float]
    ) -> None:
        """Suma scores por triggers de palabra completos no negados.

        Args:
            text: Mensaje normalizado.
            flattened: Texto sin guiones.
            scores: Mapa de scores a mutar.
        """
        for agent, words in _WORD_TRIGGERS.items():
            for word in words:
                if _is_whole_word(flattened, word) and not _is_negated(text, word):
                    scores[agent] = scores.get(agent, 0.0) + len(word)

    def _score_typos(self, text: str, scores: dict[str, float]) -> None:
        """Suma evidencia debil por typos cercanos a triggers conocidos."""
        vocabulary = {
            word
            for words in _WORD_TRIGGERS.values()
            for word in words
            if len(word) >= 6
        } | {word for word in _GUARDIAN_SPLIT_WORDS if len(word) >= 6}
        owner = {
            word: agent
            for agent, words in _WORD_TRIGGERS.items()
            for word in words
        }
        owner.update({word: "guardian" for word in _GUARDIAN_SPLIT_WORDS})
        for token in re.findall(r"[a-z]{6,}", text):
            if token in owner or _is_negated(text, token):
                continue
            for candidate in difflib.get_close_matches(token, vocabulary, n=1, cutoff=0.86):
                scores[owner[candidate]] = scores.get(owner[candidate], 0.0) + len(candidate) * 0.5

    def _record_decision(self, agent: str, score: float, message: str) -> None:
        """Registra la decision de routing en el trace.

        Args:
            agent: Agente elegido.
            score: Score obtenido por el agente elegido.
            message: Mensaje original (para el id estable de la tarea).
        """
        self._trace.record(
            DecisionRecord(
                strategy="auto_route",
                agent=agent,
                score=score,
                task_id=_task_id(message),
            )
        )

    def auto_route(self, message: str) -> str:
        """
        Auto-detecta el rol universal a partir del contenido del mensaje.

        NO requiere @. Sanea la inyeccion de prompt, analiza keywords con
        scoring ponderado, enruta al agente mas especifico y registra la
        decision en el ``DecisionTrace``. Si no hay match, el coordinador
        maneja.

        Orden de precedencia (por scoring, no por orden de busqueda):
          1. Evolve (auto-mejora del sistema)
          2. Scientist (investigacion, papers, AI/ML, patrones)
          3. Guardian (calidad, seguridad, riesgo, docs)
          4. Builder (toda implementacion)
          5. Coordinator (default)

        Args:
            message: Mensaje del usuario.

        Returns:
            Nombre del agente elegido (str).
        """
        text = _sanitize_message(message).lower()
        scores = self._score_message(text)
        best = max(scores, key=lambda name: scores[name])
        agent = best if scores[best] > 0 else "coordinator"
        self._record_decision(agent, float(scores.get(agent, 0.0)), message)
        return agent

    def route_message(self, message: str) -> str:
        """
        Enruta un mensaje al agente apropiado.
        
        Soporta:
          - @rol: mensaje (ruteo explícito)
          - mensaje sin @ (auto-detección por contenido)
          - !comandos (comandos del sistema)
        
        La auto-detección mapea a 5 roles universales:
        coordinator, builder, scientist, guardian, evolve.
        """
        # !comandos van al coordinator (que los procesa directamente)
        if message.startswith("!"):
            return "coordinator"

        # @rol: mensaje — ruteo explícito (backward compatible)
        mentions = re.findall(r"@(\w[\w-]*)", message)
        for mention in mentions:
            agent = self._resolve_agent_name(mention)
            if agent:
                return agent

        handled, agent = self._route_via_router_v2(message)
        if handled:
            return agent
        return self.auto_route(message)

    def _route_via_router_v2(self, message: str) -> tuple[bool, str]:
        """Intenta enrutar el mensaje via router_v2.

        Args:
            message: Mensaje del usuario.

        Returns:
            Tupla (resuelto, agente); (False, "") si router_v2 no resolvio.
        """
        if self._router_v2 is None:
            return False, ""
        try:
            result = self._router_v2.route_message(message)
            if isinstance(result, dict):
                return True, cast(str, result.get("agent", "coordinator"))
            if isinstance(result, str) and result:
                return True, result
        except Exception as exc:  # noqa: BLE001
            logger.warning("delegation_engine: %s", exc)
        return False, ""

    def _resolve_agent_name(self, name: str) -> str:
        """Resuelve alias (@pm, @swe) a nombre canónico usando descubrimiento recursivo.

        Delega en agent_discovery.resolve_agent_name() que construye
        el mapa de alias dinámicamente desde los perfiles de agente.
        """
        return discovery_resolve_agent_name(name, self._agents)

    def get_agent_capabilities(self) -> dict[str, list[str]]:
        """Return a dict mapping each agent name to its list of capabilities."""
        return {k: list(v) for k, v in self._capabilities.items()}

    def get_agent_for_domain(self, domain: str) -> str:
        """Return the primary agent responsible for a given domain."""
        return discovery_get_agent_for_domain(domain, self._agents)

    def list_agents(self) -> list[str]:
        """Return the list of all known agent names."""
        return discovery_list_agents(self._agents)

    def set_task_manager(self, task_manager: TaskManager) -> None:
        """Attach a TaskManager instance after construction."""
        self._task_manager = task_manager


def _slugify_func(func: str) -> str:
    """Normaliza un nombre de funcion a slug ASCII con guiones bajos.

    Args:
        func: Nombre de la funcion.

    Returns:
        Slug en minusculas sin acentos.
    """
    return (
        func.lower()
        .replace(" ", "_")
        .replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
    )
