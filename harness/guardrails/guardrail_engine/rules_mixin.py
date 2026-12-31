"""Gestion de reglas del GuardrailEngine.

Submodulo interno del paquete :mod:`harness.guardrails.guardrail_engine`.

Extraido de forma mecanica desde ``guardrail_engine.py`` (regla AGR: archivos
< 500 lineas). Define ``_RulesMixin`` con la carga de reglas built-in y la
API de gestion de reglas (add/remove/get). Los cuerpos son identicos al
original; solo cambia la ubicacion fisica del codigo.
"""

from __future__ import annotations

import logging
from typing import Any

from harness.guardrails.builtin_rules import (
    anti_code_injection,
    anti_pii_leak,
    anti_prompt_injection,
    toxicity,
)
from harness.guardrails.builtin_rules import (
    max_length as _max_length_fn,
)
from harness.guardrails.builtin_rules import (
    tool_allowlist as _tool_allowlist_fn,
)
from harness.guardrails.guardrail_types import (
    GuardrailLayer,
    GuardrailRule,
    GuardrailSeverity,
    GuardrailVerdict,
)

logger = logging.getLogger(__name__)


class _RulesMixin:
    """Carga de reglas built-in y API de gestion de reglas del motor."""

    def _add_builtin_rule(
        self,
        name: str,
        layer: GuardrailLayer,
        severity: GuardrailSeverity,
        action: GuardrailVerdict,
        check_fn: Any,
    ) -> None:
        """Registra una regla built-in en su capa via _add_rule_unchecked."""
        self._add_rule_unchecked(GuardrailRule(
            name=name,
            layer=layer,
            severity=severity,
            action=action,
            check_fn=check_fn,
        ))

    def _load_input_builtin_rules(self) -> None:
        """Carga las reglas built-in de la capa INPUT."""
        self._add_builtin_rule(
            "anti_prompt_injection", GuardrailLayer.INPUT,
            GuardrailSeverity.CRITICAL, GuardrailVerdict.BLOCK,
            anti_prompt_injection,
        )
        self._add_builtin_rule(
            "input_max_length", GuardrailLayer.INPUT,
            GuardrailSeverity.MEDIUM, GuardrailVerdict.FLAG,
            lambda t: _max_length_fn(t, max_tokens=8192),
        )
        self._add_builtin_rule(
            "input_toxicity", GuardrailLayer.INPUT,
            GuardrailSeverity.HIGH, GuardrailVerdict.FLAG,
            toxicity,
        )

    def _load_output_builtin_rules(self) -> None:
        """Carga las reglas built-in de la capa OUTPUT."""
        self._add_builtin_rule(
            "output_code_injection", GuardrailLayer.OUTPUT,
            GuardrailSeverity.CRITICAL, GuardrailVerdict.BLOCK,
            anti_code_injection,
        )
        self._add_builtin_rule(
            "output_pii_leak", GuardrailLayer.OUTPUT,
            GuardrailSeverity.HIGH, GuardrailVerdict.REWRITE,
            anti_pii_leak,
        )
        self._add_builtin_rule(
            "output_max_length", GuardrailLayer.OUTPUT,
            GuardrailSeverity.MEDIUM, GuardrailVerdict.FLAG,
            lambda t: _max_length_fn(t, max_tokens=self._max_output_tokens),
        )
        self._add_builtin_rule(
            "output_toxicity", GuardrailLayer.OUTPUT,
            GuardrailSeverity.HIGH, GuardrailVerdict.REWRITE,
            toxicity,
        )

    def _load_content_builtin_rules(self) -> None:
        """Carga las reglas built-in de la capa CONTENT."""
        self._add_builtin_rule(
            "content_pii_leak", GuardrailLayer.CONTENT,
            GuardrailSeverity.HIGH, GuardrailVerdict.REWRITE,
            anti_pii_leak,
        )
        self._add_builtin_rule(
            "content_code_injection", GuardrailLayer.CONTENT,
            GuardrailSeverity.CRITICAL, GuardrailVerdict.BLOCK,
            anti_code_injection,
        )
        self._add_builtin_rule(
            "content_toxicity", GuardrailLayer.CONTENT,
            GuardrailSeverity.HIGH, GuardrailVerdict.FLAG,
            toxicity,
        )

    def _load_tool_policy_builtin_rules(self) -> None:
        """Carga las reglas built-in de las capas TOOL y POLICY."""
        self._add_builtin_rule(
            "tool_allowlist", GuardrailLayer.TOOL,
            GuardrailSeverity.CRITICAL, GuardrailVerdict.BLOCK,
            lambda t: _tool_allowlist_fn(t, allowed_tools=self._allowed_tools),
        )
        self._add_builtin_rule(
            "governance_constraints", GuardrailLayer.POLICY,
            GuardrailSeverity.HIGH, GuardrailVerdict.FLAG,
            lambda t: self._check_governance(t),
        )

    def _load_builtin_rules(self) -> None:
        """Carga las reglas built-in en cada capa del sistema."""
        self._load_input_builtin_rules()
        self._load_output_builtin_rules()
        self._load_content_builtin_rules()
        self._load_tool_policy_builtin_rules()

    def _add_rule_unchecked(self, rule: GuardrailRule) -> None:
        """Agrega una regla sin validacion de duplicados (uso interno).

        Args:
            rule: Regla a agregar.
        """
        self._rules[rule.layer].append(rule)

    def add_rule(self, rule: GuardrailRule) -> None:
        """Agrega una regla personalizada al motor.

        La regla se asigna a su capa correspondiente. Si ya existe una
        regla con el mismo nombre en la misma capa, se sobrescribe.

        Args:
            rule: Regla a agregar.

        Raises:
            ValueError: Si el nombre de la regla esta vacio o si la capa
                no es valida.
        """
        if not rule.name or not rule.name.strip():
            raise ValueError("El nombre de la regla no puede estar vacio")

        with self._lock:
            self._rules[rule.layer] = [
                r for r in self._rules[rule.layer] if r.name != rule.name
            ]
            self._rules[rule.layer].append(rule)
            logger.info(
                "[GuardrailEngine] Regla '%s' agregada en capa %s",
                rule.name, rule.layer.value,
            )

    def remove_rule(self, name: str, layer: GuardrailLayer) -> bool:
        """Elimina una regla por nombre y capa.

        Args:
            name: Nombre de la regla a eliminar.
            layer: Capa donde buscar.

        Returns:
            True si se elimino correctamente, False si no se encontro.
        """
        with self._lock:
            initial_count: int = len(self._rules[layer])
            self._rules[layer] = [
                r for r in self._rules[layer] if r.name != name
            ]
            removed: bool = len(self._rules[layer]) < initial_count
            if removed:
                logger.info(
                    "[GuardrailEngine] Regla '%s' eliminada de capa %s",
                    name, layer.value,
                )
            return removed

    def get_rules(self, layer: GuardrailLayer | None = None) -> list[GuardrailRule]:
        """Obtiene las reglas de una capa especifica o todas.

        Args:
            layer: Capa a consultar. Si es None, retorna todas las reglas.

        Returns:
            Lista de reglas en la capa solicitada (o todas).
        """
        if layer is not None:
            return list(self._rules.get(layer, []))
        all_rules: list[GuardrailRule] = []
        for rules in self._rules.values():
            all_rules.extend(rules)
        return all_rules
