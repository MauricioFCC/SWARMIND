"""structured_enforcer.py — Salida con schema + retry con feedback (ADR-0073).

WHAT: Valida la salida cruda contra un JSON schema; si falla, re-ask al
modelo con feedback accionable del error (max max_retries intentos).
WHY: Frontera — JSON schema obligatorio da 99.9% adherencia vs <70% sin
constraint (30x menos fallos de parse); sin schema hay 300K+ respuestas
malformadas por 1M requests y cada retry sin feedback re-paga tokens.
WHERE: Votaciones, veredictos de agentes y toda salida machine-readable
del orquestador; complementa a nlt_types (que consume el dict final).

Uso:
    data = enforce_schema(retry_fn, SCHEMA, max_retries=2)
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Callable
from typing import Any

logger = logging.getLogger("harness.orchestrator.structured_enforcer")

#: Regex para extraer JSON de fences markdown u otros envoltorios.
_JSON_EXTRACT_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)

_TYPE_CHECKS: dict[str, Callable[[object], bool]] = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
}


class StructuredEnforcementError(Exception):
    """La salida no cumplio el schema tras agotar los retries."""


def _extract_json(raw: str) -> str:
    """Extrae el cuerpo JSON de un raw (soporta fences markdown).

    Args:
        raw: Texto crudo del modelo.

    Returns:
        Substring candidato a JSON (el raw completo si no hay fences).
    """
    match = _JSON_EXTRACT_RE.search(raw)
    return match.group(1) if match else raw


def _validate(
    data: object, schema: dict, strict_keys: bool = False
) -> str | None:
    """Validacion minima de schema (type/required/properties/minimum).

    Args:
        data: Objeto parseado del JSON.
        schema: JSON schema simplificado (object con required/properties).
        strict_keys: True rechaza keys inesperadas (additionalProperties
            implicito False; frontiera: 200 OK con keys trojan = deadlock).

    Returns:
        Descripcion del primer error o None si es valido.
    """
    if not isinstance(data, dict):
        return f"se esperaba objeto JSON, se recibio {type(data).__name__}"
    required = schema.get("required", [])
    properties = schema.get("properties", {})
    strict = strict_keys or schema.get("additionalProperties") is False
    if strict:
        unexpected = [k for k in data if k not in properties]
        if unexpected:
            return f"keys inesperadas fuera del schema: {', '.join(sorted(unexpected))}"
    for field in required:
        if field not in data:
            return f"falta el campo requerido '{field}'"
    return _validate_properties(data, properties)


def _validate_properties(
    data: dict[str, Any], properties: dict[str, Any],
) -> str | None:
    """Valida cada propiedad presente en los datos contra su spec.

    Args:
        data: Objeto JSON validado.
        properties: Mapa de propiedades del schema.

    Returns:
        Descripcion del primer error o None si todas son validas.
    """
    for field, spec in properties.items():
        if field not in data:
            continue
        error = _validate_property(field, spec, data[field])
        if error is not None:
            return error
    return None


def _validate_property(
    field: str, spec: dict[str, Any], value: object,
) -> str | None:
    """Valida el tipo y minimo de una propiedad concreta.

    Returns:
        Descripcion del error o None si la propiedad es valida.
    """
    expected = spec.get("type")
    checker = _TYPE_CHECKS.get(expected) if isinstance(expected, str) else None
    type_ok = checker(value) if checker is not None else True
    if not type_ok:
        return f"campo '{field}' debe ser {expected} (se recibio {type(value).__name__})"
    minimum = spec.get("minimum")
    if minimum is not None and isinstance(value, (int, float)) and value < minimum:
        return f"campo '{field}' debe ser >= {minimum} (se recibio {value})"
    return None


def action_first_instruction(max_steps: int = 5) -> str:
    """Instruccion de formato Action-First (Search 9-13, i-have-adhd 40k★).

    WHAT: Obliga a responder con 1ra linea = accion, pasos numerados
    (maximo `max_steps`), sin preambulos ni relleno.
    WHY: Frontera — elimina preambulos ("espero que esto ayude") y reduce
    tokens de output en debate_orchestrator/logs; la salida es ejecutable.
    WHERE: System prompt de agentes o `instruction=` de enforce_schema.

    Args:
        max_steps: Maximo de pasos numerados (> 0).

    Returns:
        Texto de instruccion listo para inyectar.

    Raises:
        ValueError: Si max_steps < 1 (WHAT+WHY+WHERE).
    """
    if max_steps < 1:
        raise ValueError(
            f"WHAT: max_steps invalido: {max_steps}. "
            "WHY: se necesita al menos 1 paso. "
            "WHERE: action_first_instruction"
        )
    return (
        "Formato Action-First obligatorio: la PRIMERA linea es la accion "
        f"(verbo + objeto), luego pasos numerados (maximo {max_steps}), "
        "sin preambulos, sin disculpas, sin relleno."
    )


def enforce_schema(
    retry_fn: Callable[[str], str],
    schema: dict,
    max_retries: int = 2,
    instruction: str = "Devuelve SOLO JSON valido conforme al schema.",
    strict_keys: bool = False,
) -> dict:
    """Obtiene un dict conforme al schema con retries con feedback.

    Args:
        retry_fn: (feedback) -> raw del modelo.
        schema: JSON schema simplificado (type/required/properties/minimum).
        max_retries: Intentos adicionales tras el primero.
        instruction: Feedback inicial (prompt de formato).
        strict_keys: True rechaza keys fuera del schema.

    Returns:
        Dict validado (lanza ValueError si schema vacio o
        StructuredEnforcementError tras agotar los retries).
    """
    if not schema:
        raise ValueError(
            "WHAT: schema vacio. "
            "WHY: sin schema no hay contrato que validar. "
            "WHERE: enforce_schema"
        )
    return _attempt_validation(
        retry_fn, schema, max_retries, instruction, strict_keys
    )


def _attempt_validation(
    retry_fn: Callable[[str], str],
    schema: dict[str, Any],
    max_retries: int,
    instruction: str,
    strict_keys: bool,
) -> dict[str, Any]:
    """Intenta validar la salida con feedback hasta agotar max_retries."""
    feedback = instruction
    attempts = max_retries + 1
    last_error = "sin intentos"
    for attempt in range(attempts):
        data, error = _run_attempt(retry_fn, feedback, schema, strict_keys)
        if data is not None:
            return data
        last_error = error or "error desconocido"
        feedback = f"{instruction} Error: {last_error}"
        logger.warning("structured_enforcer: intento %d fallo: %s", attempt + 1, last_error)
    raise StructuredEnforcementError(
        f"WHAT: salida no conforme al schema tras {attempts} intentos ({last_error}). "
        "WHY: el schema define el contrato machine-readable del orquestador. "
        "WHERE: enforce_schema"
    )


def _run_attempt(
    retry_fn: Callable[[str], str],
    feedback: str,
    schema: dict[str, Any],
    strict_keys: bool,
) -> tuple[dict[str, Any] | None, str | None]:
    """Ejecuta un intento: llama al modelo, parsea JSON y valida.

    Returns:
        Tupla (data, error); data es None si hubo fallo.
    """
    raw = retry_fn(feedback)
    candidate = _extract_json(str(raw))
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        return None, f"JSON malformado: {exc}"
    error = _validate(data, schema, strict_keys=strict_keys)
    if error is not None:
        return None, error
    return data, None
