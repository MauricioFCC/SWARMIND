"""Mixin de extraccion de caracteristicas para ``ShapleyFlow``.

Extraido mecanicamente de ``shapley_flow.py`` (regla AGR < 500 lineas).
Contiene ``_extract_features``, que convierte cada seccion del prompt
en metricas numericas para el modelo de valor.
"""
from __future__ import annotations

from .models import _SectionFeatures


class _FeatureExtractionMixin:
    """Extraccion de caracteristicas de secciones para el modelo de valor."""

    def _extract_features(
        self,
        sections: dict[str, str],
        section_names: list[str],
    ) -> list[_SectionFeatures]:
        """Extrae caracteristicas de cada seccion para el modelo de valor.

        Args:
            sections: Diccionario original de secciones.
            section_names: Lista ordenada de nombres de seccion.

        Returns:
            Lista de ``_SectionFeatures`` con las metricas extraidas.
        """
        return [
            self._build_section_features(idx, name, sections[name])
            for idx, name in enumerate(section_names)
        ]

    def _build_section_features(
        self, idx: int, name: str, text: str,
    ) -> _SectionFeatures:
        """Construye las caracteristicas de una seccion individual.

        Args:
            idx: Indice de posicion de la seccion.
            name: Nombre de la seccion.
            text: Texto de la seccion.

        Returns:
            ``_SectionFeatures`` con las metricas calculadas.
        """
        words = text.lower().split()
        token_count = max(1, len(text) // 4)
        unique_ratio = len(set(words)) / max(len(words), 1)
        semantic_density = min(
            self._default_semantic_density + unique_ratio * 0.5, 1.0,
        )
        has_code = "```" in text or "def " in text or "class " in text
        return _SectionFeatures(
            name=name, text=text, token_count=token_count,
            semantic_density=round(semantic_density, 4), position_index=idx,
            keyword_relevance=round(self._keyword_relevance(words), 4),
            has_code=has_code,
        )

    @staticmethod
    def _keyword_relevance(words: list[str]) -> float:
        """Calcula relevancia por densidad de keywords tecnicas.

        Args:
            words: Palabras del texto en minusculas.

        Returns:
            Relevancia normalizada en [0.0, 1.0].
        """
        tech_keywords = {
            "implement", "function", "class", "def", "import",
            "algorithm", "api", "endpoint", "database", "query",
            "test", "async", "await", "error", "exception",
            "optimize", "refactor", "deploy", "config",
        }
        keyword_matches = sum(1 for w in words if w in tech_keywords)
        return min(keyword_matches / max(len(words), 1) * 5, 1.0)
