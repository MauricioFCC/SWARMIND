"""NaturalLanguageTools chaining — mixin de encadenamiento de tools.

Extraccion mecanica del modulo original
``harness/orchestrator/natural_language_tools.py`` (sin cambios de logica
ni firmas): deteccion de conectores, parseo de cadenas y division
por conectores.
"""

from __future__ import annotations

from collections.abc import Callable
from operator import itemgetter
from typing import TYPE_CHECKING, Any

from harness.orchestrator.nlt_types import _CHAIN_CONNECTORS, NLTool, NLTResult


class _ChainingMixin:
    """Mixin con los metodos internos de encadenamiento de herramientas."""

    if TYPE_CHECKING:
        _tools: dict[str, NLTool]
        _threshold: float
        _score_tool: Callable[[str, NLTool], tuple[float, dict[str, Any]]]

    def _has_chain_connectors(self, text: str) -> bool:
        """Verifica si el texto contiene conectores de encadenamiento validos.

        Args:
            text: Texto a evaluar.

        Returns:
            True si se detecta encadenamiento valido.
        """
        segments = self._split_by_connectors(text)
        if len(segments) < 2:
            return False

        match_count = 0
        for seg in segments:
            seg = seg.strip()
            if not seg:
                continue
            scores = []
            for name, tool in self._tools.items():
                score, _ = self._score_tool(seg, tool)
                scores.append((name, score))
            scores.sort(key=lambda x: x[1], reverse=True)
            if scores and scores[0][1] >= self._threshold:
                match_count += 1
                if match_count >= 2:
                    return True
        return False

    def _parse_chain(self, text: str) -> NLTResult | None:
        """Parsea un texto con multiples intenciones encadenadas.

        Args:
            text: Texto con conectores de encadenamiento.

        Returns:
            NLTResult con el primer match y el resto encadenado,
            o None si ningun segmento supera el umbral.
        """
        segments = self._split_by_connectors(text)
        if not segments:
            return None
        first_result, chain_results = self._collect_chain(segments)
        if first_result is None:
            return None
        first_result.chain = chain_results
        if chain_results:
            first_result.confidence = min(
                1.0, first_result.confidence + 0.05,
            )
        return first_result

    def _collect_chain(
        self, segments: list[str]
    ) -> tuple[NLTResult | None, list[NLTResult]]:
        """Recoge el primer resultado y el resto encadenado por segmento.

        Args:
            segments: Segmentos de texto separados por conectores.

        Returns:
            Tupla (primer resultado o None, lista de resultados encadenados).
        """
        chain_results: list[NLTResult] = []
        first_result: NLTResult | None = None
        for segment in segments:
            segment = segment.strip()
            if not segment:
                continue
            result = self._parse_single(segment)
            if result is None:
                continue
            if first_result is None:
                first_result = result
            else:
                chain_results.append(result)
        return first_result, chain_results

    def _parse_single(self, text: str) -> NLTResult | None:
        """Parsea un segmento individual de texto (sin encadenamiento).

        Args:
            text: Segmento de texto.

        Returns:
            NLTResult o None si no hay match suficiente.
        """
        scores: list[tuple[str, float, dict[str, Any]]] = self._score_all_tools(text)
        scores.sort(key=lambda x: x[1], reverse=True)
        if not scores or scores[0][1] < self._threshold:
            return None
        best_name, best_score, best_params = scores[0]
        alternatives = [
            (name, score)
            for name, score, _ in scores[1:]
            if score >= self._threshold
        ]
        return NLTResult(
            tool=best_name,
            natural_input=text,
            structured_output={
                "action": best_name,
                "parameters": best_params,
                "original_input": text,
            },
            confidence=best_score,
            alternatives=alternatives,
        )

    def _score_all_tools(self, text: str) -> list[tuple[str, float, dict[str, Any]]]:
        """Puntua todas las herramientas registradas contra el texto.

        Args:
            text: Texto de entrada a comparar.

        Returns:
            Lista de tuplas (nombre, score, parametros) sin ordenar.
        """
        scores: list[tuple[str, float, dict[str, Any]]] = []
        for name, tool in self._tools.items():
            score, params = self._score_tool(text, tool)
            scores.append((name, score, params))
        return scores

    @staticmethod
    def _split_by_connectors(text: str) -> list[str]:
        """Divide un texto por conectores de encadenamiento.

        Args:
            text: Texto completo.

        Returns:
            Lista de segmentos.
        """
        split_points = _ChainingMixin._find_split_points(text)
        if not split_points:
            return [text]
        segments: list[str] = []
        last_end = 0
        for pos, length, _ in split_points:
            if pos > last_end:
                segment = text[last_end:pos].strip()
                if segment:
                    segments.append(segment)
                last_end = pos + length + 1
        remainder = text[last_end:].strip()
        if remainder:
            segments.append(remainder)
        return segments

    @staticmethod
    def _find_split_points(text: str) -> list[tuple[int, int, str]]:
        """Localiza y ordena los puntos de corte por conectores.

        Args:
            text: Texto completo.

        Returns:
            Lista ordenada de tuplas (posicion, longitud, conector).
        """
        text_lower = text.lower()
        split_points = []
        for connector in _CHAIN_CONNECTORS:
            conn_clean = connector.strip()
            start = 0
            while True:
                pos = text_lower.find(connector, start)
                if pos == -1:
                    break
                split_points.append((pos, len(connector.strip()), conn_clean))
                start = pos + 1
        split_points.sort(key=itemgetter(0))
        return split_points
