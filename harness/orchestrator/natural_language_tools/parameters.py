"""NaturalLanguageTools parameters — mixin de extraccion de parametros.

Extraccion mecanica del modulo original
``harness/orchestrator/natural_language_tools.py`` (sin cambios de logica
ni firmas): extraccion de parametros estructurados desde texto.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from harness.orchestrator.nlt_types import _PARAM_PATTERNS, NLTool

logger = logging.getLogger(__name__)


class _ParametersMixin:
    """Mixin con los metodos internos de extraccion de parametros."""

    def _extract_parameters(
        self,
        text: str,
        tool: NLTool,
    ) -> dict[str, Any]:
        """Extrae parametros estructurados desde el texto en lenguaje natural.

        Args:
            text: Texto del usuario en minusculas.
            tool: Herramienta objetivo.

        Returns:
            Diccionario con parametros extraidos.
        """
        params: dict[str, Any] = {}
        for param_name in tool.parameters:
            value = self._extract_one_param(text, param_name)
            if value is not None:
                params[param_name] = value
        return params

    def _extract_one_param(self, text: str, param_name: str) -> Any | None:
        """Extrae un parametro concreto del texto segun sus patrones.

        Args:
            text: Texto del usuario.
            param_name: Nombre del parametro a buscar.

        Returns:
            Valor normalizado del parametro o None si no hay match valido.
        """
        for pattern in _PARAM_PATTERNS.get(param_name, []):
            match = re.search(pattern, text, re.IGNORECASE)
            if not match:
                continue
            value = match.group(1).strip()
            if not value:
                continue
            value = re.sub(r"\s+", " ", value).strip()
            if param_name == "max":
                try:
                    value = int(value)
                except ValueError as exc:
                    logger.debug(
                        "parameters: max=%r no es entero (%s); se ignora",
                        value,
                        exc,
                    )
                    continue
            return value
        return None
