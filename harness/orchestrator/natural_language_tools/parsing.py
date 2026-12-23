"""NaturalLanguageTools parsing — mixin con la API publica de parseo.

Extraccion mecanica del modulo original
``harness/orchestrator/natural_language_tools.py`` (sin cambios de logica
ni firmas): parseo de lenguaje natural a tool call estructurada.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from harness.orchestrator.nlt_types import NLTResult

logger = logging.getLogger(__name__)


class _ParsingMixin:
    """Mixin con la API publica de parseo de lenguaje natural."""

    if TYPE_CHECKING:
        _threshold: float
        _has_chain_connectors: Callable[[str], bool]
        _parse_chain: Callable[[str], NLTResult | None]
        _score_all_tools: Callable[[str], list[tuple[str, float, dict[str, Any]]]]

    def parse(self, text: str) -> NLTResult | None:
        """Parsea texto en lenguaje natural a una llamada de herramienta.

        Args:
            text: Texto en lenguaje natural del usuario.

        Returns:
            NLTResult si hay confianza suficiente, None en caso contrario.

        Raises:
            ValueError: Si el texto esta vacio o es solo espacios.
        """
        if not text or not text.strip():
            raise ValueError("El texto de entrada no puede estar vacío")
        text_stripped = text.strip()
        chain_result = self._try_chain(text_stripped)
        if chain_result is not None:
            return chain_result
        scores = self._score_all_tools(text_stripped)
        scores.sort(key=lambda x: x[1], reverse=True)
        if not scores:
            return None
        return self._build_parse_result(scores, text_stripped)

    def _try_chain(self, text: str) -> NLTResult | None:
        """Intenta resolver el texto por encadenamiento si hay conectores.

        Args:
            text: Texto ya recortado.

        Returns:
            NLTResult del encadenamiento o None si no aplica.
        """
        if not self._has_chain_connectors(text):
            return None
        chain_result = self._parse_chain(text)
        if chain_result and chain_result.confidence >= self._threshold:
            return chain_result
        return None

    def _build_parse_result(self, scores: list[tuple[str, float, dict[str, Any]]],
                            text_stripped: str) -> NLTResult | None:
        """Selecciona el mejor candidato, registra y arma el NLTResult.

        Returns:
            NLTResult si supera el umbral, None en caso contrario.
        """
        best_name, best_score, best_params = scores[0]
        alternatives = self._ranked_alternatives(scores)
        logger.debug(
            "Parse: input='%s' -> tool='%s' confidence=%.3f alternatives=%d",
            text_stripped[:50], best_name, best_score, len(alternatives),
        )
        if best_score < self._threshold:
            logger.info(
                "Ninguna tool supera el umbral (mejor: '%s' con %.3f < %.2f)",
                best_name, best_score, self._threshold,
            )
            return None
        return NLTResult(
            tool=best_name,
            natural_input=text_stripped,
            structured_output={
                "action": best_name,
                "parameters": best_params,
                "original_input": text_stripped,
            },
            confidence=best_score,
            alternatives=alternatives,
        )

    def _ranked_alternatives(
        self, scores: list[tuple[str, float, dict[str, Any]]],
    ) -> list[tuple[str, float]]:
        """Devuelve candidatos alternativos que superan el umbral.

        Args:
            scores: Candidatos ordenados por confianza descendente.

        Returns:
            Lista (nombre, score) sin el mejor candidato.
        """
        return [
            (name, score)
            for name, score, _ in scores[1:]
            if score >= self._threshold
        ]

    def parse_batch(
        self,
        texts: list[str],
    ) -> list[NLTResult | None]:
        """Parsea multiples textos en lote.

        Args:
            texts: Lista de textos en lenguaje natural.

        Returns:
            Lista de NLTResult (o None por cada texto sin match).
        """
        return [self.parse(t) for t in texts]
