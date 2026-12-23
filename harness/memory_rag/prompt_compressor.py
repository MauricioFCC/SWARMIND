"""PromptCompressor — Core orchestration of prompt compression.

Arquitectura Hexagonal:
- Core: PromptCompressor (orquestador con API publica)
- Strategies: CompressionStrategies (implementaciones en compression_strategies.py)
- Types: CompressionResult, TokenBudget (en compression_types.py)
"""

from __future__ import annotations

import logging

from harness.memory_rag.compression_strategies import CompressionStrategies
from harness.memory_rag.compression_types import (
    DEFAULT_MAX_CONTEXT_TOKENS,
    DEFAULT_TARGET_RATIO,
    CompressionResult,
    TokenBudget,
)

logger = logging.getLogger(__name__)


class PromptCompressor(CompressionStrategies):
    """Motor de compresion de prompts multi-estrategia.

    Orquesta multiples estrategias de compresion para reducir tokens
    en prompts de sistema, conversaciones y documentos estructurados.

    Args:
        default_ratio: Ratio de compresion por defecto [0,1].
        max_context_tokens: Maximo de tokens de contexto.
        cache_size: Tamano del cache LRU (0 = sin cache).
    """

    def __init__(
        self,
        default_ratio: float = DEFAULT_TARGET_RATIO,
        max_context_tokens: int = DEFAULT_MAX_CONTEXT_TOKENS,
        cache_size: int = 50,
    ) -> None:
        """Inicializa el compresor.

        Args:
            default_ratio: Ratio de compresion por defecto.
            max_context_tokens: Limite de tokens de contexto.
            cache_size: Tamano del cache LRU.

        Raises:
            ValueError: Si default_ratio fuera [0,1].
        """
        if not 0.0 <= default_ratio <= 1.0:
            raise ValueError(
                f"[PromptCompressor] default_ratio={default_ratio} fuera de [0,1]. "
                f"WHERE: __init__."
            )
        self._default_ratio: float = default_ratio
        self._max_context_tokens: int = max(max_context_tokens, 512)
        self._cache: dict[str, CompressionResult] = {}
        self._cache_max: int = cache_size
        self._stats: dict[str, int] = self._empty_stats()
        self._init_token_counter()
        self._method_fallback: str = "extractive"
        self._current_original: str = ""
        self._current_ratio: float = default_ratio

    @staticmethod
    def _empty_stats() -> dict[str, int]:
        """Construye el diccionario de estadisticas iniciales.

        Returns:
            Dict de contadores de compresion en cero.
        """
        return {
            "total_compressions": 0,
            "extractive_count": 0,
            "abstractive_count": 0,
            "structured_count": 0,
        }

    @staticmethod
    def _empty_compression_result(method: str) -> CompressionResult:
        """Construye el resultado vacio cuando no hay texto a comprimir.

        Args:
            method: Estrategia solicitada.

        Returns:
            CompressionResult con contadores en cero y texto vacio.
        """
        return CompressionResult(
            original_tokens=0, compressed_tokens=0, ratio=1.0,
            text="", method=method,
        )

    def _init_token_counter(self) -> None:
        """Inicializa el contador de tokens (tiktoken si esta disponible)."""
        self._use_tiktoken: bool = False
        try:
            import tiktoken
            self._tiktoken_enc = tiktoken.get_encoding("cl100k_base")
            self._use_tiktoken = True
        except ImportError:
            self._tiktoken_enc = None

    def compress(
        self,
        text: str,
        target_ratio: float | None = None,
        method: str = "auto",
    ) -> CompressionResult:
        """Comprime un texto usando la mejor estrategia disponible.

        Args:
            text: Texto a comprimir.
            target_ratio: Ratio objetivo. Usa default_ratio si None.
            method: Estrategia: 'extractive', 'abstractive', 'auto'.

        Returns:
            CompressionResult con texto comprimido y metricas.
        """
        ratio: float = target_ratio if target_ratio is not None else self._default_ratio
        if not text:
            return self._empty_compression_result(method)
        cache_key: str = f"{hash(text)}_{ratio}_{method}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        original_tokens: int = self._count_tokens(text)
        actual_method: str = method if method != "auto" else self._detect_best_method(text, ratio)
        compressed: str = self._compress_with_method(text, ratio, actual_method)
        result: CompressionResult = self._build_compression_result(original_tokens, compressed, actual_method)
        self._store_compression(cache_key, result)
        return result

    def _compress_with_method(self, text: str, ratio: float, method: str) -> str:
        """Aplica la estrategia indicada y contabiliza su uso.

        Args:
            text: Texto a comprimir.
            ratio: Ratio objetivo.
            method: Estrategia resuelta ('extractive' u otra).

        Returns:
            Texto comprimido por la estrategia elegida.
        """
        if method == "extractive":
            compressed: str = self.extractive_compress(text, ratio)
            self._stats["extractive_count"] += 1
            return compressed
        compressed = self.abstractive_compress(text, ratio)
        self._stats["abstractive_count"] += 1
        return compressed

    def _build_compression_result(
        self, original_tokens: int, compressed: str, method: str
    ) -> CompressionResult:
        """Construye el resultado con tokens y ratio efectivo.

        Args:
            original_tokens: Tokens del texto original.
            compressed: Texto comprimido.
            method: Estrategia usada.

        Returns:
            CompressionResult con metricas calculadas.
        """
        compressed_tokens: int = self._count_tokens(compressed)
        actual_ratio: float = compressed_tokens / original_tokens if original_tokens > 0 else 1.0
        return CompressionResult(
            original_tokens=original_tokens,
            compressed_tokens=compressed_tokens,
            ratio=actual_ratio,
            text=compressed,
            method=method,
        )

    def _store_compression(self, cache_key: str, result: CompressionResult) -> None:
        """Actualiza estadisticas y cache LRU de compresiones.

        Args:
            cache_key: Clave de cache de la compresion.
            result: Resultado a almacenar.
        """
        self._stats["total_compressions"] += 1
        if self._cache_max > 0:
            self._cache[cache_key] = result
            if len(self._cache) > self._cache_max:
                self._cache.pop(next(iter(self._cache)))

    def extractive_compress(self, text: str, ratio: float = 0.5) -> str:
        """Compresion extractiva: elimina redundancia preservando informacion.

        Args:
            text: Texto a comprimir.
            ratio: Ratio objetivo [0,1].

        Returns:
            Texto comprimido.
        """
        text = self._normalize_whitespace(text)
        text = self._replace_filler_phrases(text)
        text = self._remove_stop_words(text)

        target_tokens: int = max(1, int(self._count_tokens(text) * ratio))
        if self._count_tokens(text) <= target_tokens:
            return text

        # Agresividad progresiva
        text = self._aggressive_extractive(text)
        return self._enforce_target_ratio(text, text, ratio)

    def abstractive_compress(self, text: str, ratio: float = 0.5) -> str:
        """Compresion abstractiva: resume secciones preservando informacion clave.

        Args:
            text: Texto a comprimir.
            ratio: Ratio objetivo [0,1].

        Returns:
            Texto comprimido.
        """
        if self._count_tokens(text) <= 50:
            return text

        sections: list[str] = self._split_into_sections(text)
        budget: int = max(1, int(self._count_tokens(text) * ratio))
        budgets: list[int] = self._distribute_budget_proportional(sections, budget)

        compressed_sections: list[str] = []
        for section, sec_budget in zip(sections, budgets):
            if self._is_critical_section(section):
                compressed_sections.append(section)
            else:
                summarized: str = self._summarize_section(section, sec_budget)
                compressed_sections.append(summarized)

        result: str = "\n".join(compressed_sections)
        return self._enforce_target_ratio(text, result, ratio)

    def compress_system_prompt(self, prompt: str, max_tokens: int = 1500) -> str:
        """Comprime un system prompt preservando reglas y rol.

        Args:
            prompt: System prompt a comprimir.
            max_tokens: Maximo de tokens deseado.

        Returns:
            System prompt comprimido.
        """
        lines: list[str] = prompt.split("\n")
        preserved: list[str] = []
        compressed: list[str] = []

        for line in lines:
            if self._is_critical_section(line) or self._has_preserved_keywords(line):
                preserved.append(line)
            else:
                compressed.append(line)

        base: str = "\n".join(preserved)
        current_tokens: int = self._count_tokens(base)
        remaining: int = max_tokens - current_tokens

        if remaining > 0:
            base = self._append_prompt_extra(base, compressed, remaining)
        return base[:max_tokens * 4]

    def _append_prompt_extra(self, base: str, compressed: list[str], remaining: int) -> str:
        """Agrega al prompt base el texto extra comprimido y truncado.

        Args:
            base: Texto base con lineas preservadas.
            compressed: Lineas no preservadas.
            remaining: Tokens disponibles.

        Returns:
            Prompt base con el extra agregado si cabe.
        """
        extra: str = "\n".join(compressed)
        extra_compressed: str = self._aggressive_extractive(extra)
        extra_truncated: str = extra_compressed[:remaining * 4]
        return base + "\n" + extra_truncated if extra_truncated else base

    def compress_conversation(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 4000,
        preserve_system: bool = True,
    ) -> list[dict[str, str]]:
        """Comprime una conversacion multi-turno.

        Args:
            messages: Lista de mensajes {role, content}.
            max_tokens: Maximo de tokens total.
            preserve_system: Preservar mensajes system.

        Returns:
            Lista de mensajes comprimidos.
        """
        if not messages:
            return messages
        system_msgs, other_msgs = self._partition_conversation(messages, preserve_system)
        system_tokens: int = sum(self._count_tokens(m.get("content", "")) for m in system_msgs)
        remaining: int = max(64, max_tokens - system_tokens)
        if len(other_msgs) > 4:
            other_msgs = self._compress_middle_messages(other_msgs)
        self._apply_proportional_budget(other_msgs, remaining)
        return system_msgs + other_msgs

    @staticmethod
    def _partition_conversation(
        messages: list[dict[str, str]], preserve_system: bool
    ) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
        """Separa mensajes system preservados del resto de la conversacion.

        Args:
            messages: Lista de mensajes {role, content}.
            preserve_system: Si se preservan mensajes system.

        Returns:
            Tupla (system_msgs, other_msgs).
        """
        system_msgs: list[dict[str, str]] = []
        other_msgs: list[dict[str, str]] = []
        for msg in messages:
            if preserve_system and msg.get("role") == "system":
                system_msgs.append(msg)
            else:
                other_msgs.append(msg)
        return system_msgs, other_msgs

    def _compress_middle_messages(
        self, other_msgs: list[dict[str, str]]
    ) -> list[dict[str, str]]:
        """Comprime los mensajes centrales conservando primero y ultimos.

        Args:
            other_msgs: Mensajes no-system (mas de 4).

        Returns:
            Lista reconstruida head + middle + tail.
        """
        head: list[dict[str, str]] = other_msgs[:2]
        tail: list[dict[str, str]] = other_msgs[-2:]
        middle: list[dict[str, str]] = other_msgs[2:-2]
        for msg in middle:
            content: str = msg.get("content", "")
            compressed: str = self._aggressive_extractive(content)
            msg["content"] = compressed[:100]
        return head + middle + tail

    def _apply_proportional_budget(
        self, other_msgs: list[dict[str, str]], remaining: int
    ) -> None:
        """Recorta contenido de mensajes proporcionalmente al budget restante.

        Args:
            other_msgs: Mensajes no-system a recortar in-place.
            remaining: Tokens disponibles para esos mensajes.
        """
        total_other: int = sum(self._count_tokens(m.get("content", "")) for m in other_msgs)
        if total_other > remaining:
            ratio: float = remaining / total_other if total_other > 0 else 1.0
            for msg in other_msgs:
                content = msg.get("content", "")
                target: int = max(10, int(self._count_tokens(content) * ratio))
                if self._count_tokens(content) > target:
                    msg["content"] = self._aggressive_extractive(content)[:target * 4]

    def allocate_budget(
        self,
        sections: dict[str, str],
        total_tokens: int,
    ) -> TokenBudget:
        """Asigna presupuesto de tokens entre secciones.

        Args:
            sections: Mapa de nombre -> contenido.
            total_tokens: Tokens totales disponibles.

        Returns:
            TokenBudget con asignacion por seccion.
        """
        total: int = sum(self._count_tokens(v) for v in sections.values())
        if total == 0:
            return TokenBudget(total=total_tokens, used=0, remaining=total_tokens)

        budgets, used = self._distribute_budget(sections, total, total_tokens)
        remaining: int = max(0, total_tokens - used)
        return TokenBudget(
            total=total_tokens,
            used=used,
            remaining=remaining,
            sections=budgets,
        )

    def _distribute_budget(
        self, sections: dict[str, str], total: int, total_tokens: int
    ) -> tuple[dict[str, int], int]:
        """Reparte el presupuesto proporcionalmente al tamano de cada seccion.

        Args:
            sections: Mapa de nombre -> contenido.
            total: Tokens totales de todas las secciones.
            total_tokens: Presupuesto total a repartir.

        Returns:
            Tupla (budgets por seccion, tokens usados).
        """
        budgets: dict[str, int] = {}
        used: int = 0
        for name, content in sections.items():
            proportion: float = self._count_tokens(content) / total
            allocated: int = max(10, int(total_tokens * proportion))
            budgets[name] = allocated
            used += allocated
        return budgets, used

    def get_stats(self) -> dict[str, int]:
        """Retorna estadisticas de compresion.

        Returns:
            Dict con total_compressions, extractive_count, etc.
        """
        return dict(self._stats)

    def clear_cache(self) -> int:
        """Limpia el cache interno.

        Returns:
            Numero de entradas eliminadas.
        """
        count: int = len(self._cache)
        self._cache.clear()
        return count
