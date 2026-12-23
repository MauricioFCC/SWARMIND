"""Mixin de presupuesto de tokens para ``ContextAssembler``.

Extraido mecanicamente de ``context_assembler.py`` (regla AGR < 500
lineas). Contiene ``_apply_token_budget``, ``_estimate_tokens`` y
``compact_context``, que truncan y compactan el contexto ensamblado
para que quepa dentro del presupuesto.
"""
from __future__ import annotations

import logging
from typing import Any

from harness.common import estimate_tokens, truncate_by_budget

from .models import ContextAssembly

logger = logging.getLogger("harness.memory_rag.context_assembler")


class _TokenBudgetMixin:
    """Aplicacion de presupuesto de tokens y compactacion de historial."""

    def _apply_token_budget(
        self,
        assembly: ContextAssembly,
        max_tokens: int,
    ) -> ContextAssembly:
        """Trunca el contexto ensamblado para que quepa en ``max_tokens``.

        Args:
            assembly: Contexto ensamblado a truncar in-place.
            max_tokens: Presupuesto maximo de tokens.

        Returns:
            El mismo ``assembly`` truncado con ``total_tokens_used``.
        """
        self._truncate_sections(assembly, max_tokens)
        assembly.conversation_history = self.compact_context(
            assembly.conversation_history, max_messages=8,
        )
        remaining = self._remaining_budget(assembly, max_tokens)
        assembly.conversation_history = truncate_by_budget(
            assembly.conversation_history,
            get_tokens=estimate_tokens,
            budget=remaining,
            safety_margin=0.9,
        )
        used = self._used_tokens(assembly)
        self._warn_if_exceeded(used, max_tokens)
        assembly.metadata["total_tokens_used"] = used
        return assembly

    def _truncate_sections(self, assembly: ContextAssembly, max_tokens: int) -> None:
        """Trunca docs relevantes y task_context al presupuesto dado.

        Args:
            assembly: Contexto ensamblado (mutado in-place).
            max_tokens: Presupuesto maximo de tokens.
        """
        assembly.relevant_docs = truncate_by_budget(
            assembly.relevant_docs,
            get_tokens=self._doc_tokens,
            budget=max_tokens,
            safety_margin=0.9,
            sort_key=lambda d: d.get("score", 0.0),
        )
        assembly.task_context = truncate_by_budget(
            assembly.task_context,
            get_tokens=self._task_tokens,
            budget=max_tokens - estimate_tokens(assembly.instructions),
            safety_margin=0.9,
        )

    @staticmethod
    def _doc_tokens(doc: dict[str, Any]) -> int:
        """Estima tokens de la metadata de un documento.

        Args:
            doc: Documento con metadata.

        Returns:
            Tokens estimados de la metadata serializada.
        """
        return estimate_tokens(str(doc.get("metadata", {})))

    @staticmethod
    def _task_tokens(task: dict[str, Any]) -> int:
        """Estima tokens de la metadata de una tarea.

        Args:
            task: Tarea con metadata.

        Returns:
            Tokens estimados de la metadata serializada.
        """
        return estimate_tokens(str(task.get("metadata", {})))

    def _remaining_budget(self, assembly: ContextAssembly, max_tokens: int) -> int:
        """Presupuesto restante tras instrucciones, docs y tareas.

        Args:
            assembly: Contexto ensamblado.
            max_tokens: Presupuesto maximo de tokens.

        Returns:
            Tokens disponibles para el historial de conversacion.
        """
        remaining = max_tokens - estimate_tokens(assembly.instructions)
        remaining -= sum(self._doc_tokens(d) for d in assembly.relevant_docs)
        remaining -= sum(self._task_tokens(t) for t in assembly.task_context)
        return remaining

    def _used_tokens(self, assembly: ContextAssembly) -> int:
        """Recalcula el total de tokens usados en el contexto.

        Args:
            assembly: Contexto ensamblado.

        Returns:
            Tokens totales estimados (instrucciones, docs, tareas, historial).
        """
        used = estimate_tokens(assembly.instructions)
        used += sum(self._doc_tokens(d) for d in assembly.relevant_docs)
        used += sum(self._task_tokens(t) for t in assembly.task_context)
        used += sum(estimate_tokens(h) for h in assembly.conversation_history)
        return used

    @staticmethod
    def _warn_if_exceeded(used: int, max_tokens: int) -> None:
        """Registra warning si el uso de tokens excede el presupuesto.

        Args:
            used: Tokens usados.
            max_tokens: Presupuesto maximo.
        """
        if used > max_tokens:
            logger.warning(
                "Token budget exceeded: %d/%d tokens used (%.1f%%).",
                used, max_tokens, (used / max_tokens) * 100,
            )

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """
        Token estimation: delega en harness.common.estimate_tokens.

        Usa tiktoken si disponible, fallback a chars/4.
        """
        return estimate_tokens(text)

    def compact_context(
        self,
        conversation_history: list[str],
        max_messages: int = 8,
    ) -> list[str]:
        """Compacta el historial de conversacion para ahorrar tokens.

        Estrategia: mantiene los ultimos N mensajes y resume los anteriores
        en una linea ``[COMPACTED]`` (max 300 chars).

        Args:
            conversation_history: Lista de mensajes del historial.
            max_messages: Maximo de mensajes a mantener completos.

        Returns:
            Lista compactada de mensajes.
        """
        if not conversation_history or len(conversation_history) <= max_messages:
            return conversation_history
        keep_count = max(2, max_messages - 1)
        keep = conversation_history[-keep_count:]
        compress = conversation_history[:-keep_count]
        summary_lines = [msg[:100] + "..." if len(msg) > 100 else msg for msg in compress]
        compacted = self._with_summary(summary_lines, compress, keep)
        logger.debug(
            "Context compaction: %d -> %d messages",
            len(conversation_history),
            len(compacted),
        )
        return compacted

    @staticmethod
    def _with_summary(
        summary_lines: list[str],
        compress: list[str],
        keep: list[str],
    ) -> list[str]:
        """Antepone el resumen compactado a los mensajes conservados.

        Args:
            summary_lines: Lineas resumidas de los mensajes antiguos.
            compress: Mensajes antiguos originales.
            keep: Mensajes recientes conservados intactos.

        Returns:
            Lista compactada con summary (si hay) mas ``keep``.
        """
        if not summary_lines:
            return keep
        summary = f"[COMPACTED] {len(compress)} earlier messages: {' | '.join(summary_lines[-3:])}"
        return [summary[:300]] + keep
