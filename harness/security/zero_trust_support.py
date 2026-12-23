"""Helpers privados de politicas e identidad para ``zero_trust``.

WHAT: lookup de politicas (exacta, wildcard, rol) y validacion de pertenencia
de token. WHY: mantener ``zero_trust.py`` por debajo de 500 lineas (regla AGR)
sin cambiar la API publica. WHERE: importado por ``zero_trust.py``.
"""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger("harness.security.zero_trust")


def lookup_exact_policy(
    policies: dict[str, dict[str, bool]], resource: str, action: str
) -> bool | None:
    """Busca una politica exacta recurso/accion.

    Args:
        policies: Mapa recurso -> accion -> permitido.
        resource: Recurso solicitado.
        action: Accion solicitada.

    Returns:
        Veredicto booleano o None si la regla exacta no existe.
    """
    rules = policies.get(resource)
    return rules[action] if rules is not None and action in rules else None


def lookup_wildcard_policy(
    policies: dict[str, dict[str, bool]], resource: str, action: str
) -> bool | None:
    """Busca politicas wildcard por recurso y wildcard global.

    Args:
        policies: Mapa recurso -> accion -> permitido.
        resource: Recurso solicitado.
        action: Accion solicitada.

    Returns:
        Veredicto booleano o None si ninguna regla wildcard coincide.
    """
    parts = resource.split("/")
    wildcards = ["/".join(parts[:i]) + "/*" for i in range(len(parts), 0, -1)]
    wildcards.append("*")
    for wildcard in wildcards:
        rules = policies.get(wildcard)
        if rules is not None and action in rules:
            return rules[action]
    return None


def role_allows(
    role_permissions: dict[Any, set[str]],
    role: Any,
    resource: str,
    action: str,
) -> bool:
    """Indica si el rol concede el permiso ``recurso:accion``.

    Args:
        role_permissions: Permisos por rol.
        role: Rol del agente.
        resource: Recurso solicitado.
        action: Accion solicitada.

    Returns:
        True si el permiso esta en el conjunto del rol.
    """
    grants = role_permissions.get(role)
    return grants is not None and f"{resource}:{action}" in grants


def identity_token_matches(
    agent_id: str,
    agent_token: Any,
    required_permission: str | None,
) -> bool:
    """Valida pertenencia del token y permiso requerido del agente.

    Args:
        agent_id: ID del agente a verificar.
        agent_token: Token ya validado por el gestor.
        required_permission: Permiso requerido o None.

    Returns:
        True si el token pertenece al agente y cubre el permiso.
    """
    if agent_token.agent_id != agent_id:
        logger.warning("[ZeroTrust] Token no pertenece al agente: %s", agent_id)
        return False
    if required_permission and required_permission not in agent_token.scopes:
        logger.warning(
            "[ZeroTrust] Agente %s no tiene permiso: %s",
            agent_id, required_permission,
        )
        return False
    return True
