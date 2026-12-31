"""Clase ``TaskPlanner`` — descomposición de mensajes en planes DAG.

Extracción mecánica desde ``harness/orchestrator/task_planner.py``
(sin cambios de lógica).

El logger se resuelve vía el paquete en tiempo de llamada
(``import harness.orchestrator.task_planner as _pkg``) manteniendo el nombre
de logger original ``harness.orchestrator.task_planner``.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

import harness.orchestrator.task_planner as _pkg
from harness.memory_rag.compaction import structured_compact

from .models import SubTask, TaskPlan
from .templates import SUBTASK_TEMPLATES

if TYPE_CHECKING:
    from harness.orchestrator.scope_analyzer import ScopeAnalyzer

_STACK_KEYWORDS: dict[str, str] = {
    "rust": "Rust",
    "go": "Go",
    "golang": "Go",
    "python": "Python",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "react": "React",
    "svelte": "Svelte",
    "vue": "Vue.js",
}

_FRAMEWORK_KEYWORDS: dict[str, str] = {
    "axum": "Axum",
    "actix": "Actix-web",
    "django": "Django",
    "flask": "Flask",
    "fastapi": "FastAPI",
    "spring": "Spring Boot",
    "next": "Next.js",
    "express": "Express.js",
    "gin": "Gin",
}

_DOMAIN_KEYWORDS: dict[str, str] = {
    "trading": "trading cuantitativo",
    "web": "web",
    "api": "API",
    "mobile": "móvil",
    "cli": "CLI",
    "database": "base de datos",
    "ml": "machine learning",
    "ai": "inteligencia artificial",
    "blockchain": "blockchain",
    "security": "seguridad",
}


def _match_first_keyword(msg_lower: str, mapping: dict[str, str]) -> str:
    """Devuelve el primer valor cuyo keyword aparece en el mensaje.

    Args:
        msg_lower: Mensaje en minusculas.
        mapping: Mapa keyword -> nombre canonico en orden de preferencia.

    Returns:
        Nombre detectado o cadena vacia si ninguno coincide.
    """
    for keyword, name in mapping.items():
        if keyword in msg_lower:
            return name
    return ""


class TaskPlanner:
    """
    Decomposes user messages into structured execution plans (DAG).

    Usage:
        planner = TaskPlanner()
        plan = planner.decompose("implementa una API REST en Rust")
        for level in plan.get_levels():
            for subtask in level:
                print(f"[{subtask.agent}] {subtask.description}")
    """

    # Mapa de confidence_impact por tipo de template
    _TEMPLATE_CONFIDENCE_IMPACT: ClassVar[dict[str, str]] = {
        "security_audit": "critical",
        "deploy": "critical",
        "implement_api": "high",
        "fix_bug": "critical",
        "docs": "validation",
        "test": "validation",
    }

    def __init__(self) -> None:
        self._counter: int = 0
        self._injector = None  # Lazy import
        self._scope_analyzer: ScopeAnalyzer | None = None  # Lazy import

    def _get_injector(self):
        """Lazy import de ContextInjector para evitar circular imports."""
        if self._injector is None:
            from harness.memory_rag.context_injector import ContextInjector
            self._injector = ContextInjector(always_inject=True)
        return self._injector

    def _get_scope_analyzer(self) -> ScopeAnalyzer:
        """Lazy import de ScopeAnalyzer para evitar circular imports."""
        if self._scope_analyzer is None:
            from harness.orchestrator.scope_analyzer import ScopeAnalyzer
            self._scope_analyzer = ScopeAnalyzer()
        return self._scope_analyzer

    def decompose(self, message: str) -> TaskPlan:
        """
        Decompose a user message into a structured TaskPlan.

        Strategy:
          1. Detect task type from keywords and patterns
          2. Load matching template (o genera uno dinamico segun alcance)
          3. Customize subtasks based on specifics in message
          4. Assign a session ID

        DYNAMIC SCALING: Si el template detectado es "swarm_default",
        el ScopeAnalyzer determina cuantos builders/guardians lanzar
        segun la cantidad de trabajo detectada en el mensaje.

        Args:
            message: The user's request/message.

        Returns:
            A TaskPlan with subtasks organized for DAG execution.
        """
        msg_lower = message.lower()
        template_name, template = self._detect_template(msg_lower)
        specifics = self._extract_specifics(message)
        self._compact_specifics_context(specifics)
        template_name, template = self._apply_dynamic_scaling(
            template_name, template, message,
        )
        subtasks = self._build_subtasks(template, specifics, template_name)
        return self._finalize_plan(message, template_name, template, subtasks)

    def _compact_specifics_context(
        self, specifics: dict[str, Any],
    ) -> None:
        """Compacta el contexto del plan si supera 500 caracteres."""
        agent_context = specifics.get("context", "")
        if agent_context and len(agent_context) > 500:
            agent_context = structured_compact(agent_context, budget_ratio=0.6)
            specifics["context"] = agent_context

    def _apply_dynamic_scaling(
        self, template_name: str, template: dict[str, Any], message: str,
    ) -> tuple[str, dict[str, Any]]:
        """Aplica escalado dinamico por alcance si el template es swarm_default."""
        if template_name != "swarm_default":
            return template_name, template
        analyzer = self._get_scope_analyzer()
        scope = analyzer.analyze(message)
        template_name = analyzer.get_template_name(scope)
        subtask_dicts = analyzer.generate_subtasks(scope)
        template = {"description": f"dynamic_{scope.level}", "subtasks": subtask_dicts}
        return template_name, template

    def _build_subtasks(
        self,
        template: dict[str, Any],
        specifics: dict[str, Any],
        template_name: str,
    ) -> list[SubTask]:
        """Construye las subtasks del template con descripcion personalizada."""
        subtasks: list[SubTask] = []
        idx_to_id: dict[int, str] = {}
        for idx, tpl in enumerate(template["subtasks"]):
            self._counter += 1
            subtask_id = f"st-{self._counter}"
            idx_to_id[idx] = subtask_id
            dep_ids = [idx_to_id[dep] for dep in tpl["deps"] if dep in idx_to_id]
            description = self._customize_description(tpl["description"], specifics)
            injector = self._get_injector()
            injected_desc = injector.inject(description, agent_role=tpl["agent"])
            subtasks.append(SubTask(
                id=subtask_id,
                agent=tpl["agent"],
                description=injected_desc,
                dependencies=dep_ids,
                expected_output=tpl["expected_output"],
                context_hint=specifics.get("context", tpl.get("context_hint", "")),
                confidence_impact=self._TEMPLATE_CONFIDENCE_IMPACT.get(
                    template_name, tpl.get("confidence_impact", "neutral")
                ),
            ))
        return subtasks

    def _finalize_plan(
        self,
        message: str,
        template_name: str,
        template: dict[str, Any],
        subtasks: list[SubTask],
    ) -> TaskPlan:
        """Crea el TaskPlan con session_id y registra el resumen del plan."""
        import uuid
        plan = TaskPlan(
            session_id=str(uuid.uuid4())[:8],
            original_message=message,
            subtasks=subtasks,
            template_name=template_name,
        )
        _pkg.logger.info(
            "Plan %s [%s]: %s — %d subtasks en %d niveles",
            plan.session_id, template_name, template["description"],
            len(plan.subtasks), len(plan.get_levels()),
        )
        return plan

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _detect_template(
        self, msg_lower: str,
    ) -> tuple[str, dict[str, Any]]:
        """Detecta el template mas adecuado para un mensaje.

        Returns:
            Tupla (template_name, template_dict).
        """
        specific = self._match_specific_template(msg_lower)
        if specific is not None:
            return specific
        swarm_triggers = SUBTASK_TEMPLATES["swarm_default"].get("triggers", [])
        swarm_score = sum(1 for t in swarm_triggers if t in msg_lower)
        if swarm_score >= 1:
            _pkg.logger.debug("SWARM DINAMICO (score=%d)", swarm_score)
            return "swarm_default", SUBTASK_TEMPLATES["swarm_default"]
        return self._best_scored_template(msg_lower)

    def _match_specific_template(
        self, msg_lower: str,
    ) -> tuple[str, dict[str, Any]] | None:
        """Busca un template especifico con umbral alto (>=3 keywords)."""
        for name, tpl in SUBTASK_TEMPLATES.items():
            triggers = tpl.get("triggers", [])
            if not triggers or name in ("swarm_default", "general"):
                continue
            score = sum(1 for t in triggers if t in msg_lower)
            if score >= 3:
                _pkg.logger.debug("Specific template %s selected (score=%d)", name, score)
                return name, tpl
        return None

    def _best_scored_template(
        self, msg_lower: str,
    ) -> tuple[str, dict[str, Any]]:
        """Elige el template con mayor score de triggers (fallback general)."""
        best_score = 0
        best_name = "general"
        best_template = SUBTASK_TEMPLATES["general"]
        for name, tpl in SUBTASK_TEMPLATES.items():
            triggers = tpl.get("triggers", [])
            if not triggers or name == "swarm_default":
                continue
            score = sum(1 for t in triggers if t in msg_lower)
            if score > best_score:
                best_score = score
                best_name = name
                best_template = tpl
                _pkg.logger.debug("Template %s score=%d", name, score)
        return best_name, best_template

    def _extract_specifics(self, message: str) -> dict[str, Any]:
        """Extrae stack, framework, dominio y contexto del mensaje.

        Args:
            message: Mensaje del usuario.

        Returns:
            Dict con 'stack', 'framework', 'domain' y 'context'.
        """
        msg_lower = message.lower()
        specifics: dict[str, Any] = {
            "stack": _match_first_keyword(msg_lower, _STACK_KEYWORDS),
            "framework": _match_first_keyword(msg_lower, _FRAMEWORK_KEYWORDS),
            "domain": _match_first_keyword(msg_lower, _DOMAIN_KEYWORDS),
            "context": "",
        }
        specifics["context"] = self._build_context_summary(specifics)
        return specifics

    def _build_context_summary(self, specifics: dict[str, Any]) -> str:
        """Construye el resumen de contexto con stack/framework/dominio."""
        parts = []
        if specifics["stack"]:
            parts.append(f"Stack: {specifics['stack']}")
        if specifics["framework"]:
            parts.append(f"Framework: {specifics['framework']}")
        if specifics["domain"]:
            parts.append(f"Dominio: {specifics['domain']}")
        return ". ".join(parts) if parts else ""

    def _customize_description(self, description: str, specifics: dict) -> str:
        """Inject specifics into a subtask description."""
        if specifics["stack"] and "stack" in description.lower():
            return description
        if specifics["stack"]:
            description = description.replace(
                "usar el stack especificado",
                f"usar {specifics['stack']}"
            )
        return description
