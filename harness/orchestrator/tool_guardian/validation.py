"""ToolGuardian validation — mixin con validacion de llamadas a tools.

Extraccion mecanica del modulo original
``harness/orchestrator/tool_guardian.py`` (sin cambios de logica
ni firmas): validate_tool_call y validaciones contextuales.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from .constants import DANGEROUS_PATTERNS, OBFUSCATION_PATTERNS
from .models import ToolPolicy, ToolRiskLevel

logger = logging.getLogger(__name__)


def _scan_dangerous_patterns(tool_code: str, matched_patterns: list[str]) -> int:
    """Suma riesgo por patrones peligrosos y registra las coincidencias."""
    risk_score = 0
    for pattern in DANGEROUS_PATTERNS:
        matches = re.findall(pattern, tool_code, re.IGNORECASE)
        if matches:
            risk_score += len(matches) * 2
            matched_patterns.append(pattern)
    return risk_score


def _scan_obfuscation(tool_code: str, matched_patterns: list[str]) -> int:
    """Suma riesgo por patrones de ofuscacion detectados en el codigo."""
    risk_score = 0
    for ob_pattern in OBFUSCATION_PATTERNS:
        if re.search(ob_pattern, tool_code, re.IGNORECASE):
            risk_score += 3
            matched_patterns.append(ob_pattern)
    return risk_score


class _ValidationMixin:
    """Mixin con la API publica de validacion de llamadas."""

    _policies: dict[str, ToolPolicy]
    _strict: bool

    # ------------------------------------------------------------------
    # API publica — Validacion de llamadas
    # ------------------------------------------------------------------

    def _is_blocked_action(self, policy: ToolPolicy, action: str, tool_name: str) -> bool:
        """Indica si la accion contiene alguna accion bloqueada por la politica."""
        action_lower = action.lower()
        for blocked in policy.blocked_actions:
            if blocked.lower() in action_lower:
                logger.warning(
                    "ToolGuardian: accion bloqueada '%s' en tool '%s'",
                    action, tool_name,
                )
                return True
        return False

    def validate_tool_call(
        self,
        tool_name: str,
        action: str,
        args: dict[str, Any] | None = None,
    ) -> bool:
        """Valida si una llamada a tool esta permitida segun la politica."""
        policy = self._policies.get(tool_name)
        if policy is None:
            logger.warning("ToolGuardian: sin politica para tool '%s'", tool_name)
            return False
        if self._is_blocked_action(policy, action, tool_name):
            return False
        action_lower = action.lower()
        if action_lower in [a.lower() for a in policy.allowed_actions]:
            return not (args and not self._validate_contextual(policy, action_lower, args))
        if self._strict:
            logger.warning(
                "ToolGuardian: accion '%s' no permitida en tool '%s' (strict)",
                action, tool_name,
            )
            return False
        logger.info(
            "ToolGuardian: accion '%s' en tool '%s' no listada, permitida",
            action, tool_name,
        )
        return True

    def _validate_contextual(
        self,
        policy: ToolPolicy,
        action: str,
        args: dict[str, Any],
    ) -> bool:
        """Validaciones contextuales adicionales (rutas, dominios, etc.)."""
        if policy.allowed_paths and "path" in args:
            path = args["path"]
            if not any(path.startswith(allowed) for allowed in policy.allowed_paths):
                logger.warning(
                    "ToolGuardian: ruta '%s' no permitida para tool '%s'",
                    path, policy.name,
                )
                return False
        if policy.allowed_domains and "url" in args:
            url = args["url"]
            domain_match = any(domain in url for domain in policy.allowed_domains)
            if not domain_match:
                logger.warning(
                    "ToolGuardian: dominio en '%s' no permitido para tool '%s'",
                    url, policy.name,
                )
                return False
        return True

    def analyze_tool(self, tool_name: str, tool_code: str) -> ToolRiskLevel:
        """Analiza el riesgo de una tool mediante analisis estatico.

        Es el Stage 4 del pipeline progresivo de caracterizacion.

        Args:
            tool_name: Nombre de la tool (para contexto).
            tool_code: Codigo fuente de la tool.

        Returns:
            ToolRiskLevel: SAFE, SUSPICIOUS o MALICIOUS.
        """
        return self._analyze_tool_risk(tool_name, tool_code)

    def _analyze_tool_risk(self, tool_name: str, tool_code: str) -> ToolRiskLevel:
        """Realiza analisis estatico basado en patrones peligrosos y ofuscacion."""
        if not tool_code or not tool_code.strip():
            logger.info("ToolGuardian: tool '%s' sin codigo, SAFE", tool_name)
            return ToolRiskLevel.SAFE
        matched_patterns: list[str] = []
        risk_score = _scan_dangerous_patterns(tool_code, matched_patterns)
        risk_score += _scan_obfuscation(tool_code, matched_patterns)
        if '"""' not in tool_code and "'''" not in tool_code:
            risk_score += 1
        total_lines = tool_code.strip().split("\n")
        code_no_comment = [line for line in total_lines if line.strip() and not line.strip().startswith("#")]
        if len(total_lines) > 20 and len(code_no_comment) / len(total_lines) > 0.85:
            risk_score += 1
        if matched_patterns:
            logger.info(
                "ToolGuardian: tool '%s' matched %d patrones peligrosos",
                tool_name, len(matched_patterns),
            )
        if risk_score >= 6:
            return ToolRiskLevel.MALICIOUS
        elif risk_score >= 3:
            return ToolRiskLevel.SUSPICIOUS
        return ToolRiskLevel.SAFE
