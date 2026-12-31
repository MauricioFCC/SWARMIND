"""Mixin de normalizacion para ``CompressionStrategies``.

Extraido mecanicamente de ``compression_strategies.py`` (regla AGR < 500
lineas). Contiene los metodos de normalizacion de whitespace, reemplazo
de frases de relleno, eliminacion de stop words y compresion extractiva
agresiva.
"""
from __future__ import annotations

import logging
import re

from harness.memory_rag.compression_types import FILLER_PATTERNS, STOP_WORDS

logger = logging.getLogger("harness.memory_rag.compression_strategies")


class _NormalizationMixin:
    """Metodos de normalizacion y compresion extractiva basica."""

    def _normalize_whitespace(self, text: str) -> str:
        """
        Normaliza whitespace: elimina espacios multiples, lineas vacias
        repetidas, y espacios al inicio/fin de lineas.

        Args:
            text: Texto a normalizar.

        Returns:
            Texto con whitespace normalizado.
        """
        # Colapsar 3+ newlines a 2
        text = re.sub(r'\n{3,}', '\n\n', text)
        # Eliminar espacios al final de cada linea
        text = re.sub(r'[ \t]+\n', '\n', text)
        # Colapsar 2+ espacios a 1
        text = re.sub(r' {2,}', ' ', text)
        # Eliminar lineas que son solo whitespace
        text = re.sub(r'^[ \t]+$', '', text, flags=re.MULTILINE)
        return text.strip()

    def _replace_filler_phrases(self, text: str) -> str:
        """
        Reemplaza frases de relleno por equivalentes mas cortos.

        Args:
            text: Texto a procesar.

        Returns:
            Texto con frases reemplazadas.
        """
        result = text
        for pattern, replacement in FILLER_PATTERNS:
            try:
                result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
            except re.error as exc:
                logger.warning(
                    "WHAT: Error en regex filler '%s' -> '%s': %s. "
                    "WHY: Pattern regex invalido. "
                    "WHERE: PromptCompressor._replace_filler_phrases",
                    pattern, replacement, exc,
                )
                continue
        return result

    def _remove_stop_words(self, text: str) -> str:
        """
        Elimina stop words preservando palabras clave criticas.

        Estrategia:
        - Recorre cada linea del texto.
        - Para cada palabra, verifica si es stop word.
        - NO elimina si la palabra forma parte de una palabra clave preservada.
        - NO elimina si la linea contiene terminos criticos (instrucciones).

        Args:
            text: Texto a procesar.

        Returns:
            Texto con stop words eliminadas.
        """
        result_lines = [self._filter_stop_word_line(line) for line in text.split("\n")]
        return "\n".join(result_lines)

    def _filter_stop_word_line(self, line: str) -> str:
        """Filtra stop words de una linea preservando codigo y claves.

        Args:
            line: Linea original del texto.

        Returns:
            Linea filtrada o la original si debe preservarse intacta.
        """
        stripped = line.strip()
        if not stripped:
            return line
        if self._has_preserved_keywords(stripped) or self._looks_like_code(stripped):
            return line
        words = stripped.split()
        filtered = [w for w in words if w.lower().strip(".,;:!?()[]{}'\"") not in STOP_WORDS]
        return " ".join(filtered) if filtered else line

    def _aggressive_extractive(self, text: str) -> str:
        """
        Compresion extractiva agresiva para ratios bajos (<0.4).

        Ademas de stop words, elimina:
        - Adverbios de modo innecesarios
        - Calificativos debiles
        - Lineas de logging/debug
        - Parentesis con informacion redundante
        - Lineas que contienen solo articulos + sustantivos sin verbo

        Args:
            text: Texto a comprimir agresivamente.

        Returns:
            Texto comprimido agresivamente.
        """
        # Eliminar lineas de logging
        log_pattern = re.compile(
            r'^\s*(DEBUG|INFO|WARN(ING)?|ERROR|TRACE)\s*(\[.*?\])?\s*:',
            re.IGNORECASE,
        )
        result: list[str] = []
        for line in text.split("\n"):
            kept = self._aggressive_keep_line(line, log_pattern)
            if kept is not None:
                result.append(kept)
        return "\n".join(result)

    def _aggressive_keep_line(self, line: str, log_pattern: re.Pattern[str]) -> str | None:
        """Decide si una linea sobrevive a la compresion agresiva.

        Args:
            line: Linea original del texto.
            log_pattern: Patron compilado de lineas de logging.

        Returns:
            Linea a conservar (posiblemente acortada) o ``None`` si se elimina.
        """
        stripped = line.strip()
        if not stripped or log_pattern.match(stripped):
            return None
        if re.match(r'^[=\-#*\s]{10,}$', stripped):
            return None
        if len(stripped.split()) > 15 and not self._has_verb(stripped):
            return " ".join(stripped.split()[:8])
        return line
