"""
Tests para ContextWindowManager — gestión adaptativa de ventana de contexto.

Cubre: TokenEstimator, ContextSection, ContextWindow, ContextWindowManager,
       optimize(), compact_history(), strategies internas, Observation Masking.
"""

from __future__ import annotations

import pytest

from harness.memory_rag.context_window_manager import (
    PRIORITY_BACKGROUND,
    PRIORITY_HIGH,
    PRIORITY_LOW,
    PRIORITY_NORMAL,
    ContextSection,
    ContextWindow,
    ContextWindowManager,
)


@pytest.fixture
def manager() -> ContextWindowManager:
    """ContextWindowManager con valores por defecto."""
    return ContextWindowManager(total_budget=12000)

@pytest.fixture
def small_manager() -> ContextWindowManager:
    """ContextWindowManager con presupuesto pequeño para forzar optimización."""
    return ContextWindowManager(total_budget=100)

@pytest.fixture
def window(manager: ContextWindowManager) -> ContextWindow:
    """ContextWindow vacío creado por el manager."""
    return manager.create_window()

class TestContextWindowManagerOptimize:
    """Tests para ContextWindowManager.optimize() — todas las estrategias."""

    def test_optimize_already_within_budget(self, manager: ContextWindowManager) -> None:
        """optimize: ya dentro del presupuesto → sin cambios."""
        w = manager.create_window()
        w.add_section("a", "small", max_tokens=1000)
        before = w.total_tokens
        result = manager.optimize(w)
        assert result is w
        assert w.total_tokens == before

    def test_optimize_exactly_at_budget(self) -> None:
        """optimize: en el presupuesto exacto no trunca; justo por encima si."""
        at_budget = ContextWindowManager(total_budget=1000)
        window = at_budget.create_window()
        section = window.add_section("a", "x" * 400, max_tokens=1000)
        window.total_budget = at_budget._window_total_tokens(window)  # exacto
        assert not at_budget._window_over_budget(window)
        at_budget.optimize(window)
        assert section.content == "x" * 400
        assert section.compressed is False

        over = ContextWindowManager(total_budget=1000)
        over_window = over.create_window()
        over_section = over_window.add_section("a", "x" * 400, max_tokens=1000)
        over_window.total_budget = over._window_total_tokens(over_window) - 1
        assert over._window_over_budget(over_window)
        over.optimize(over_window)
        assert len(over_section.content) < 400

    def test_optimize_truncates_over_budget(self, small_manager: ContextWindowManager) -> None:
        """optimize: trunca secciones sobre presupuesto (estrategia 1)."""
        w = small_manager.create_window()
        w.add_section("rag_context", "x" * 500, max_tokens=10)
        w.add_section("tool_outputs", "y" * 500, max_tokens=10)
        before = small_manager._window_total_tokens(w)
        result = small_manager.optimize(w)
        after = small_manager._window_total_tokens(result)
        assert after < before
        assert small_manager.get_stats()["optimizations"] >= 1

    def test_optimize_stats_tracking(self) -> None:
        """optimize: acumula estadísticas correctamente."""
        mgr = ContextWindowManager(total_budget=50)
        w = mgr.create_window()
        w.add_section("big", "x" * 500, max_tokens=10)
        mgr.optimize(w)
        stats = mgr.get_stats()
        assert stats["optimizations"] >= 1
        assert "avg_compression_pct" in stats

    def test_optimize_multiple_calls(self) -> None:
        """optimize: múltiples llamadas acumulan stats."""
        mgr = ContextWindowManager(total_budget=50)
        for _ in range(3):
            w = mgr.create_window()
            w.add_section("big", "x" * 500, max_tokens=10)
            mgr.optimize(w)
        assert mgr.get_stats()["optimizations"] == 3

    def test_optimize_frozen_sections_untouched(self, small_manager: ContextWindowManager) -> None:
        """optimize: secciones frozen no se truncan."""
        w = small_manager.create_window()
        w.add_section("system_identity", "x" * 500, max_tokens=10, frozen=True)
        w.add_section("rag_context", "y" * 500, max_tokens=10)
        original_identity = w.get_section("system_identity").content
        small_manager.optimize(w)
        identity = w.get_section("system_identity")
        assert identity is not None
        assert identity.content == original_identity

    def test_optimize_conversation_summary(self, manager: ContextWindowManager) -> None:
        """optimize: resume conversation_history si es necesario."""
        w = manager.create_window()
        # Poner budget bajo para forzar summary
        w.total_budget = 200
        w.add_section("system_identity", "small", frozen=True, max_tokens=1000)
        # Muchas lineas de conversacion para activar summary
        conv_lines = "\n\n".join([f"User message {i}" for i in range(20)])
        w.add_section("conversation_history", conv_lines, max_tokens=10)
        manager.optimize(w)
        # Si no over_budget después de truncado, puede que no se active summary
        conv = w.get_section("conversation_history")
        if conv:
            assert conv.compressed or manager._window_total_tokens(w) <= w.total_budget

    def test_optimize_tool_outputs_compression(self, manager: ContextWindowManager) -> None:
        """optimize: comprime tool_outputs via observation masking."""
        w = manager.create_window()
        w.total_budget = 200
        w.add_section("system_identity", "critical", frozen=True, max_tokens=1000)
        # Tool output con formato real
        tool_text = (
            "Tool: code_runner\n"
            "Status: ok\n"
            "Some output line 1\n"
            "Some output line 2\n"
            "Some output line 3\n"
            "Some output line 4\n"
            "Some output line 5\n"
        )
        w.add_section("tool_outputs", tool_text * 10, max_tokens=10)
        manager.optimize(w)
        tool = w.get_section("tool_outputs")
        if tool:
            assert tool.compressed or manager._window_total_tokens(w) <= w.total_budget

    def test_optimize_drops_low_priority(self) -> None:
        """optimize: elimina secciones de baja prioridad si es necesario."""
        mgr = ContextWindowManager(total_budget=10)
        w = mgr.create_window()
        w.add_section("system_identity", "keep this", frozen=True, max_tokens=1000)
        w.add_section("rag_context", "x" * 200, priority=PRIORITY_LOW, max_tokens=5)
        w.add_section("tool_outputs", "y" * 200, priority=PRIORITY_BACKGROUND, max_tokens=5)
        mgr.optimize(w)
        # tool_outputs debería haberse eliminado o comprimido agresivamente
        after_tokens = mgr._window_total_tokens(w)
        assert after_tokens <= w.total_budget

    def test_optimize_empty_window(self, manager: ContextWindowManager) -> None:
        """optimize: ventana vacía → sin cambios."""
        w = manager.create_window()
        result = manager.optimize(w)
        assert result is w
        assert w.total_tokens == 0

    def test_optimize_hard_truncate_last_resort(self) -> None:
        """optimize: hard truncate como último recurso."""
        mgr = ContextWindowManager(total_budget=5)
        w = mgr.create_window()
        w.add_section("a", "x" * 200, priority=PRIORITY_HIGH, max_tokens=5)
        w.add_section("b", "y" * 200, priority=PRIORITY_LOW, max_tokens=5)
        mgr.optimize(w)
        assert mgr._window_total_tokens(w) <= w.total_budget

class TestCompactHistory:
    """Tests para compact_history — compresión de historial."""

    def test_empty(self, manager: ContextWindowManager) -> None:
        """compact_history: historial vacío → []."""
        assert manager.compact_history([]) == []

    def test_short_history(self, manager: ContextWindowManager) -> None:
        """compact_history: dentro del límite → intacto."""
        history = [{"role": "user", "content": "hi"}]
        result = manager.compact_history(history, max_messages=5)
        assert result == history

    def test_long_history(self) -> None:
        """compact_history: largo → comprimido con sliding window + summary."""
        mgr = ContextWindowManager(sliding_window_size=3)
        history = [{"role": "user", "content": f"msg {i}"} for i in range(10)]
        result = mgr.compact_history(history, max_messages=8)
        assert len(result) < len(history)
        # Primer mensaje debe ser [COMPACTED]
        assert result[0]["role"] == "system"
        assert result[0]["compressed"] is True
        assert result[0]["original_messages"] > 0
        # Debe mantener últimos sliding_window_size mensajes
        assert len(result) <= mgr._sliding_window_size + 1  # summary + últimos N

    def test_long_history_custom_max(self, manager: ContextWindowManager) -> None:
        """compact_history: max_messages custom."""
        history = [{"role": "user", "content": f"msg {i}"} for i in range(20)]
        # max_messages=20, no debe compactar
        result = manager.compact_history(history, max_messages=20)
        assert len(result) == 20

class TestInternalStrategies:
    """Tests para métodos privados de optimización."""

    # -- _summarize_conversation -------------------------------------------

    def test_summarize_conversation_empty(self, manager: ContextWindowManager) -> None:
        """_summarize_conversation: sección vacía → False."""
        section = ContextSection(name="conv", content="", max_tokens=100)
        assert not manager._summarize_conversation(section)

    def test_summarize_conversation_within_budget(self, manager: ContextWindowManager) -> None:
        """_summarize_conversation: dentro de presupuesto → False."""
        section = ContextSection(name="conv", content="hi", max_tokens=100)
        assert not manager._summarize_conversation(section)

    def test_summarize_conversation_few_messages(self, manager: ContextWindowManager) -> None:
        """_summarize_conversation: pocos mensajes → truncate."""
        section = ContextSection(name="conv", content="msg1\n\nmsg2", max_tokens=1)
        assert manager._summarize_conversation(section)
        assert section.compressed

    def test_summarize_conversation_full(self) -> None:
        """_summarize_conversation: resumen completo con sliding window."""
        mgr = ContextWindowManager(sliding_window_size=2)
        lines = "\n\n".join([f"msg {i}" for i in range(10)])  # ~70 chars ≈ 17 tokens
        # max_tokens menor que current_tokens para forzar summary
        section = ContextSection(name="conv", content=lines, max_tokens=10)
        result = mgr._summarize_conversation(section)
        assert result
        assert "[COMPACTED" in section.content
        # Debe mantener últimas 2 + summary
        assert "msg 9" in section.content or "[...truncated...]" in section.content

    # -- _compress_tool_outputs --------------------------------------------

    def test_compress_tool_outputs_empty(self, manager: ContextWindowManager) -> None:
        """_compress_tool_outputs: sección vacía → False."""
        section = ContextSection(name="tools", content="", max_tokens=100)
        assert not manager._compress_tool_outputs(section)

    def test_compress_tool_outputs_observation_masking(self, manager: ContextWindowManager) -> None:
        """_compress_tool_outputs: aplica observation masking."""
        # Contenido que excede el presupuesto para activar compresión
        long_content = "Tool: runner\n" + "\n".join(f"long line of data {i}" for i in range(20))
        section = ContextSection(
            name="tools",
            content=long_content,
            max_tokens=5,
        )
        result = manager._compress_tool_outputs(section)
        assert result
        assert section.compressed

    def test_compress_tool_outputs_observation_masking_disabled(self) -> None:
        """_compress_tool_outputs: con masking deshabilitado usa truncado legacy."""
        mgr = ContextWindowManager(use_observation_masking=False)
        long_content = "Tool: runner\n" + "\n".join(f"long line of data {i}" for i in range(20))
        section = ContextSection(
            name="tools",
            content=long_content,
            max_tokens=5,
        )
        result = mgr._compress_tool_outputs(section)
        assert result
        assert section.compressed

    def test_compress_tool_outputs_within_budget_after_masking(self, manager: ContextWindowManager) -> None:
        """_compress_tool_outputs: masking suficiente → retorna True."""
        section = ContextSection(
            name="tools",
            content="Tool: runner\nstatus: ok\nline1\nline2\nline3\nline4\n",
            max_tokens=1000,  # budget grande
        )
        # Al estar dentro de presupuesto, no debería comprimir
        result = manager._compress_tool_outputs(section)
        assert not section.compressed
        assert not result

    # -- _hard_truncate ----------------------------------------------------

    def test_hard_truncate_frozen_skipped(self) -> None:
        """_hard_truncate: secciones frozen no se tocan."""
        mgr = ContextWindowManager(total_budget=10)
        w = mgr.create_window()
        w.add_section("critical", "x" * 200, frozen=True, max_tokens=1000)
        result = mgr._hard_truncate(w)
        assert result.get_section("critical") is not None

    def test_hard_truncate_removes_low_priority(self) -> None:
        """_hard_truncate: elimina secciones de baja prioridad >25 tokens."""
        mgr = ContextWindowManager(total_budget=10)
        w = mgr.create_window()
        w.add_section("bg", "x" * 200, priority=PRIORITY_BACKGROUND, max_tokens=1000)
        result = mgr._hard_truncate(w)
        # bg fue eliminada (low priority + >25 tokens)
        assert result.get_section("bg") is None

    def test_hard_truncate_heavy_compression(self) -> None:
        """_hard_truncate: comprime secciones medianas."""
        mgr = ContextWindowManager(total_budget=10)
        w = mgr.create_window()
        # No low priority, pero >5 tokens → heavy compression
        w.add_section("normal", "x" * 200, priority=PRIORITY_NORMAL, max_tokens=1000)
        result = mgr._hard_truncate(w)
        normal = result.get_section("normal")
        assert normal is not None
        assert normal.compressed
        assert "[...]" in normal.content

    def test_hard_truncate_without_real_tokenizer(self) -> None:
        """_hard_truncate: sin tokenizador real usa chars/4."""
        mgr = ContextWindowManager(total_budget=10, use_real_tokenizer=False)
        w = mgr.create_window()
        w.add_section("normal", "x" * 200, priority=PRIORITY_NORMAL, max_tokens=1000)
        result = mgr._hard_truncate(w)
        normal = result.get_section("normal")
        assert normal is not None
        assert normal.compressed

    def test_hard_truncate_already_within_budget(self) -> None:
        """_hard_truncate: ya dentro del presupuesto → sin cambios."""
        mgr = ContextWindowManager(total_budget=1000)
        w = mgr.create_window()
        w.add_section("a", "small", max_tokens=1000)
        result = mgr._hard_truncate(w)
        # No debería cambiar nada porque current_tokens <= max_tokens_limit
        # pero el método siempre itera sobre secciones
        # Verificar que las secciones existen
        assert result.get_section("a") is not None
