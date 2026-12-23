"""Mixin de heuristica textual para ``CompressionStrategies``.

Extraido mecanicamente de ``compression_strategies.py`` (regla AGR < 500
lineas). Contiene heuristicas de texto: palabras clave preservadas,
verbos, deteccion de codigo, lineas de stop words y enforcement del
ratio objetivo.
"""
from __future__ import annotations

import re

from harness.memory_rag.compression_types import CHARS_PER_TOKEN, PRESERVED_KEYWORDS, STOP_WORDS


class _TextHeuristicsMixin:
    """Heuristicas de analisis textual para la compresion."""

    def _has_preserved_keywords(self, text: str) -> bool:
        """
        Verifica si un texto contiene palabras clave que deben preservarse.

        Args:
            text: Texto a verificar.

        Returns:
            True si contiene palabras clave preservadas.
        """
        lower = text.lower()
        for keyword in PRESERVED_KEYWORDS:
            # La lista mezcla mayusculas ("TODO","FIXME") y minusculas
            # ("deprecated"); comparar sin normalizar dejaba muertas las
            # mayusculas, que eran justo las de codigo.
            if keyword.lower() in lower:
                return True
        return False

    def _has_verb(self, text: str) -> bool:
        """
        Heuristico simple: verifica si el texto contiene verbos comunes.

        Args:
            text: Texto a verificar.

        Returns:
            True si contiene al menos un verbo conocido.
        """
        verbs = {
            "es", "son", "fue", "era", "ser", "estar", "tener", "hacer",
            "puede", "debe", "va", "dice", "tiene", "estan", "esta",
            "is", "are", "was", "were", "be", "have", "has", "do",
            "does", "can", "must", "will", "would", "shall", "may",
            "need", "use", "uses", "used", "using",
            "crea", "crear", "creado", "genera", "generar", "generado",
            "procesa", "procesar", "procesado", "ejecuta", "ejecutar",
            "ejecutado", "obtiene", "obtener", "obtenido", "devuelve",
            "devolver", "devuelto", "define", "definir", "definido",
        }
        words = set(text.lower().split())
        return bool(words & verbs)

    def _looks_like_code(self, text: str) -> bool:
        """
        Determina si un texto parece codigo (debe preservarse intacto).

        Args:
            text: Texto a verificar.

        Returns:
            True si parece codigo.
        """
        code_patterns = [
            r'\b(def|class|import|from|return|if __name__|async def)\b',
            r'^\s*(def |class |import |from |return |async )',
            r'[{}]\s*$',  # Termina con llave
            r'^\s*@\w+',  # Decorador
            r'^\s*\/\/',  # Comentario de codigo
            r'^\s*#include',  # C/C++
            r'^\s*(public|private|protected|static|void|int|str|bool)\s',
            r'function\s+\w+\s*\(',
        ]
        for pattern in code_patterns:
            if re.search(pattern, text, re.MULTILINE):
                return True
        return False

    @staticmethod
    def _line_is_only_stop_words(line: str) -> bool:
        """
        Verifica si una linea contiene solo stop words.

        Args:
            line: Linea de texto a verificar.

        Returns:
            True si todas las palabras son stop words.
        """
        if not line or not line.strip():
            return True
        words = line.strip().lower().split()
        if not words:
            return True
        # Eliminar signos de puntuacion
        clean_words = [w.strip(".,;:!?()[]{}\"'") for w in words]
        # Si hay al menos una palabra que no es stop word, la linea es util
        non_stop = [w for w in clean_words if w and w not in STOP_WORDS]
        return len(non_stop) == 0

    def _enforce_target_ratio(self, original: str, compressed: str, ratio: float) -> str:
        """Asegura que el texto comprimido cumpla con el ratio objetivo.

        Trunca lineas de baja prioridad sin llamar a ``extractive_compress``
        (evita recursion infinita) y luego acota caracteres si hace falta.

        Args:
            original: Texto original (para referencia).
            compressed: Texto ya comprimido.
            ratio: Ratio objetivo.

        Returns:
            Texto que cumple (o se acerca) al ratio objetivo.
        """
        current = compressed
        target_tokens = max(1, int(self._count_tokens(original) * ratio))
        for _ in range(3):
            current_tokens = self._count_tokens(current)
            if current_tokens <= target_tokens or current_tokens / max(target_tokens, 1) <= 1.1:
                break
            current = self._prune_lines_once(current, target_tokens)
        if self._count_tokens(current) > target_tokens:
            current = self._truncate_to_target(current, target_tokens)
        return current

    def _prune_lines_once(self, current: str, target_tokens: int) -> str:
        """Aplica una pasada de poda de lineas de baja prioridad.

        Args:
            current: Texto actual.
            target_tokens: Tokens objetivo.

        Returns:
            Texto tras eliminar lineas cortas y/o de baja prioridad.
        """
        lines = [line for line in current.split("\n") if len(line.strip()) > 3]
        if self._count_tokens("\n".join(lines)) > target_tokens:
            lines = self._select_critical_lines(lines)
        return "\n".join(lines)

    def _select_critical_lines(self, lines: list[str]) -> list[str]:
        """Conserva lineas criticas o al menos la mitad de las mas largas.

        Args:
            lines: Lineas candidatas actuales.

        Returns:
            Lineas seleccionadas para la siguiente iteracion.
        """
        critical_lines: list[str] = []
        for line in lines:
            stripped = line.strip()
            keep = (
                self._has_preserved_keywords(stripped)
                or self._looks_like_code(stripped)
                or not self._line_is_only_stop_words(stripped)
            )
            if keep:
                critical_lines.append(line)
        if len(critical_lines) >= len(lines) // 2:
            return critical_lines
        keep_count = max(len(critical_lines), len(lines) // 2)
        return sorted(lines, key=len, reverse=True)[:keep_count]

    def _truncate_to_target(self, current: str, target_tokens: int) -> str:
        """Recorta por caracteres al final sin partir una palabra.

        Args:
            current: Texto actual que excede el objetivo.
            target_tokens: Tokens objetivo.

        Returns:
            Texto truncado con ``...`` si excede ``max_chars``.
        """
        max_chars = int(target_tokens * CHARS_PER_TOKEN)
        if len(current) <= max_chars:
            return current
        truncated = current[:max_chars]
        last_space = truncated.rfind(" ")
        if last_space > max_chars * 0.8:
            truncated = truncated[:last_space]
        return truncated + "..."
