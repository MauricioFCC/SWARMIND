"""NaturalLanguageTools scoring — mixin con scoring semantico.

Extraccion mecanica del modulo original
``harness/orchestrator/natural_language_tools.py`` (sin cambios de logica
ni firmas): stemming, tokenizacion, token overlap y score de confianza.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from difflib import SequenceMatcher
from typing import TYPE_CHECKING, Any

from harness.orchestrator.nlt_types import _STOPWORDS, NLTool


class _ScoringMixin:
    """Mixin con los metodos internos de scoring semantico."""

    if TYPE_CHECKING:
        _extract_parameters: Callable[[str, NLTool], dict[str, Any]]

    @staticmethod
    def _stem(word: str) -> str:
        """Reduce una palabra a su raiz (stemming simple espanol/ingles).

        Aplica reglas de stemming para verbos y nombres espanoles,
        eliminando sufijos de infinitivo, conjugaciones y derivaciones
        nominales comunes.

        Args:
            word: Palabra en minusculas.

        Returns:
            Raiz estimada de la palabra.
        """
        if len(word) < 5:
            return word
        for suffix in ("ar", "er", "ir"):
            if word.endswith(suffix) and len(word) > 4:
                return word[:-2]
        stripped = _ScoringMixin._strip_suffix(word)
        if stripped is not None:
            return stripped
        if word.endswith("cion") and len(word) > 6:
            return word[:-4]
        if word.endswith("miento") and len(word) > 8:
            return word[:-6]
        if word.endswith("encia") and len(word) > 6:
            return word[:-5]
        return word

    @staticmethod
    def _strip_suffix(word: str) -> str | None:
        """Prueba sufijos verbales/derivados y retorna la raiz o None.

        Args:
            word: Palabra en minusculas.

        Returns:
            Palabra sin sufijo si coincide, o None.
        """
        suffixes = (
            "ando", "iendo", "ando",
            "asteis", "isteis", "abais",
            "aron", "eron", "aban", "asen",
            "aria", "eria", "iria",
            "arias", "erias", "irias",
            "iamos", "erais",
            "aste", "iste",
            "aba", "ada", "ado", "ido",
            "ian", "ias",
        )
        for suffix in suffixes:
            if word.endswith(suffix) and len(word) - len(suffix) >= 3:
                return word[:-len(suffix)]
        return None

    def _score_tool(
        self,
        text: str,
        tool: NLTool,
    ) -> tuple[float, dict[str, Any]]:
        """Calcula la confianza del matching entre texto y herramienta.

        Combina senales con pesos adaptativos: overlap de nombre, stem
        match, substring, descripcion, ejemplos y fuzzy matching.

        Args:
            text: Texto del usuario normalizado.
            tool: Herramienta a evaluar.

        Returns:
            Tupla (confianza, parametros_extraidos).
        """
        text_lower = text.lower()
        tokens_input = self._tokenize(text_lower)
        if not tokens_input:
            return 0.0, {}
        score = self._tool_signals_score(text_lower, tokens_input, tool)
        params = self._extract_parameters(text_lower, tool)
        return min(score, 1.0), params

    def _tool_signals_score(
        self,
        text_lower: str,
        tokens_input: set[str],
        tool: NLTool,
    ) -> float:
        """Suma las seis senales ponderadas de matching texto-herramienta.

        Returns:
            Score combinado sin acotar a 1.0.
        """
        name_lower = tool.name.lower()
        name_tokens = self._tokenize(name_lower)
        name_stem = self._stem(name_lower)
        stems_input = {self._stem(t) for t in tokens_input}
        score = 0.15 * self._token_overlap(tokens_input, name_tokens)
        if self._stem_matches(name_stem, tokens_input, stems_input):
            score += 0.20
        if name_lower in text_lower or (
            len(name_stem) > 3 and name_stem in text_lower
        ):
            score += 0.10
        desc_tokens = self._tokenize(tool.description.lower())
        score += 0.20 * self._token_overlap(tokens_input, desc_tokens)
        score += 0.20 * self._example_signal(tool, tokens_input)
        score += 0.15 * self._fuzzy_stem_signal(
            name_stem, name_lower, stems_input
        )
        return score

    @staticmethod
    def _stem_matches(
        name_stem: str,
        tokens_input: set[str],
        stems_input: set[str],
    ) -> bool:
        """Indica si el stem del nombre coincide con algun token/stem.

        Args:
            name_stem: Stem del nombre de la herramienta.
            tokens_input: Tokens de la entrada.
            stems_input: Stems de la entrada.

        Returns:
            True si hay match por prefijo en cualquier direccion.
        """
        return any(t.startswith(name_stem) for t in tokens_input) or any(
            name_stem.startswith(t) for t in stems_input
        )

    def _example_signal(self, tool: NLTool, tokens_input: set[str]) -> float:
        """Calcula el mejor overlap entre la entrada y los ejemplos.

        Args:
            tool: Herramienta evaluada.
            tokens_input: Tokens de la entrada.

        Returns:
            Mejor Jaccard overlap contra los ejemplos (0.0 si no hay).
        """
        if not tool.examples:
            return 0.0
        best = 0.0
        for example in tool.examples:
            ex_tokens = self._tokenize(example.lower())
            best = max(best, self._token_overlap(tokens_input, ex_tokens))
        return best

    @staticmethod
    def _fuzzy_stem_signal(
        name_stem: str,
        name_lower: str,
        stems_input: set[str],
    ) -> float:
        """Calcula el ratio de similitud entre nombre y stems de entrada.

        Args:
            name_stem: Stem del nombre de la herramienta.
            name_lower: Nombre en minusculas (fallback si stem vacio).
            stems_input: Stems de la entrada.

        Returns:
            Ratio SequenceMatcher en [0, 1].
        """
        input_stem_text = " ".join(sorted(stems_input))
        name_stem_text = name_stem or name_lower
        return SequenceMatcher(None, name_stem_text, input_stem_text).ratio()

    def _token_overlap(
        self,
        tokens_a: set[str],
        tokens_b: set[str],
    ) -> float:
        """Calcula el Jaccard overlap entre dos conjuntos de tokens.

        Args:
            tokens_a: Primer conjunto de tokens.
            tokens_b: Segundo conjunto de tokens.

        Returns:
            Coeficiente de Jaccard (0.0 a 1.0).
        """
        if not tokens_a or not tokens_b:
            return 0.0
        intersection = tokens_a & tokens_b
        union = tokens_a | tokens_b
        return len(intersection) / len(union)

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """Tokeniza y normaliza un texto, removiendo stopwords.

        Args:
            text: Texto a tokenizar.

        Returns:
            Conjunto de tokens significativos (sin stopwords).
        """
        tokens = re.findall(r"[a-záéíóúüñ]+", text.lower())
        return {
            t for t in tokens
            if t not in _STOPWORDS and len(t) > 1
        }
