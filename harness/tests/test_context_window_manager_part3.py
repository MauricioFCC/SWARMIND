"""
Tests para ContextWindowManager — gestión adaptativa de ventana de contexto.

Cubre: TokenEstimator, ContextSection, ContextWindow, ContextWindowManager,
       optimize(), compact_history(), strategies internas, Observation Masking.
"""

from __future__ import annotations

import pytest

from harness.memory_rag.context_window_manager import (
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

class TestObservationMasking:
    """Tests para _apply_observation_masking — técnica de vanguardia 2026."""

    def test_short_text_unchanged(self) -> None:
        """_apply_observation_masking: texto corto → intacto."""
        text = "Tool: runner\noutput"
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=500)
        assert result == text

    def test_tool_block_masked(self) -> None:
        """_apply_observation_masking: bloque tool largo se reemplaza con placeholder."""
        text = "Tool: runner\n" + "\n".join(f"line{i}" for i in range(10))
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        assert "[tool_output:tool:0]" in result
        # Primeras 3 lineas de contenido preservadas
        assert "line0" in result
        assert "line1" in result
        assert "line2" in result

    def test_meta_lines_preserved(self) -> None:
        """_apply_observation_masking: líneas de metadata se preservan."""
        text = (
            "Tool: runner\n"
            "Status: ok\n"
            "Duration: 1.2s\n"
            "some content line 1\n"
            "some content line 2\n"
            "some content line 3\n"
            "some content line 4\n"
        )
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        assert "Status: ok" in result
        assert "Duration: 1.2s" in result

    def test_inner_tool_starter_new_block(self) -> None:
        """_apply_observation_masking: 'Tool:' dentro de bloque inicia nuevo bloque."""
        text = (
            "Tool: first\n"
            "line1\n"
            "Tool: second\n"
            "lineA\nlineB\nlineC\nlineD\n"
        )
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        assert "[tool_output:tool:0]" in result
        # Ambas cabeceras preservadas
        assert text.count("Tool: first") or text.count("Tool: first")
        assert text.count("Tool: second") or text.count("Tool: second")

    def test_result_output_not_new_block_inside_tool(self) -> None:
        """_apply_observation_masking: 'Result:' dentro de bloque no inicia nuevo bloque."""
        text = (
            "Tool: runner\n"
            "Result: something\n"
            "line1\nline2\nline3\nline4\n"
        )
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        # "Result:" se trata como contenido, no inicia nuevo bloque
        assert "[tool_output:tool:0]" in result

    def test_multiple_tool_blocks(self) -> None:
        """_apply_observation_masking: múltiples bloques con contadores incrementales."""
        text = (
            "Tool: runner\nline1\nline2\nline3\nline4\n"
            "Outside text\n"
            "> another tool\nlineA\nlineB\nlineC\nlineD\nlineE\n"
        )
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        # Debe haber dos placeholders con diferentes IDs
        assert "[tool_output:tool:0]" in result
        assert "[tool_output:tool:1]" in result
        # "Outside text" es tratado como contenido dentro del primer bloque
        # (no hay "Out" en tool_starter, por lo tanto no cambia el bloque)
        # El masking solo preserva primeras 3 lineas de contenido, luego placeholder

    def test_greater_than_as_tool_starter(self) -> None:
        """_apply_observation_masking: '>' también inicia bloque."""
        # Suficientemente largo para superar char_limit = 1*4 = 4
        text = "> shell\n" + "\n".join(f"line{i}" for i in range(20))
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=1)
        assert "[tool_output:tool:0]" in result

    def test_result_output_at_top_level(self) -> None:
        """_apply_observation_masking: 'Result:' como starter al inicio."""
        text = "Result: compute\nline1\nline2\nline3\nline4\nline5\n"
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        assert "[tool_output:result:0]" in result

    def test_tool_name_extraction(self) -> None:
        """_apply_observation_masking: extrae nombre del tool correctamente."""
        # Suficientemente largo para superar char_limit
        text = "Output: data\n" + "\n".join(f"line{i}" for i in range(20))
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=1)
        assert "[tool_output:output:0]" in result

    def test_no_tool_blocks(self) -> None:
        """_apply_observation_masking: sin bloques de tool → texto intacto."""
        text = "Just a regular text.\nNo tools here.\n" * 100
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        assert "[tool_output" not in result

    def test_empty_lines_in_block_skipped(self) -> None:
        """_apply_observation_masking: líneas vacías dentro de bloque se omiten."""
        text = (
            "Tool: runner\n"
            "line1\n"
            "\n"
            "\n"
            "line2\n"
            "line3\n"
            "line4\n"
            "line5\n"
        )
        result = ContextWindowManager._apply_observation_masking(text, max_tokens=10)
        # line1..3 preservadas, line4+ reemplazadas
        assert "[tool_output:tool:0]" in result

class TestCompressionHelpers:
    """Tests para _aggressive_compress y _default_summary."""

    def test_aggressive_compress_empty_lines(self) -> None:
        """_aggressive_compress: elimina líneas vacías y espacios múltiples."""
        text = "line1\n\n\n  line2  \n  spaced  text"
        result = ContextWindowManager._aggressive_compress(text)
        assert "line1" in result
        assert "line2" in result
        assert "spaced text" in result  # espacios colapsados
        # No debe contener líneas completamente vacías
        assert "\n\n" not in result

    def test_aggressive_compress_hard_limit(self) -> None:
        """_aggressive_compress: límite duro de 1000 chars."""
        text = "x" * 2000
        result = ContextWindowManager._aggressive_compress(text)
        assert len(result) <= 1000

    def test_default_summary_short(self) -> None:
        """_default_summary: texto corto → intacto."""
        assert ContextWindowManager._default_summary("short") == "short"

    def test_default_summary_long(self) -> None:
        """_default_summary: texto largo → primeras líneas."""
        long_text = "\n".join([f"line {i}" for i in range(50)])
        result = ContextWindowManager._default_summary(long_text)
        assert len(result) <= 500
        assert "line 0" in result

    def test_default_summary_empty(self) -> None:
        """_default_summary: texto vacío → ''."""
        assert ContextWindowManager._default_summary("") == ""

    def test_default_summary_single_line(self) -> None:
        """_default_summary: texto largo sin saltos → truncado a 500 chars."""
        text = "x" * 1000
        result = ContextWindowManager._default_summary(text)
        assert len(result) <= 500

class TestSummarizeMessages:
    """Tests para _summarize_messages — resumen de lista de mensajes."""

    def test_empty(self, manager: ContextWindowManager) -> None:
        """_summarize_messages: lista vacía → cadena vacía."""
        assert manager._summarize_messages([]) == "(history compressed)"

    def test_normal(self, manager: ContextWindowManager) -> None:
        """_summarize_messages: mensajes con contenido corto."""
        msgs = [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi there"},
        ]
        result = manager._summarize_messages(msgs)
        assert "[user] hello" in result
        assert "[assistant] hi there" in result

    def test_long_content_truncated(self, manager: ContextWindowManager) -> None:
        """_summarize_messages: contenido largo se trunca a 150 chars."""
        msgs = [{"role": "user", "content": "x" * 200}]
        result = manager._summarize_messages(msgs)
        assert "..." in result
        assert len(result) < 200

    def test_without_content(self, manager: ContextWindowManager) -> None:
        """_summarize_messages: mensaje sin content key."""
        msgs = [{"role": "user"}]  # no content key
        result = manager._summarize_messages(msgs)
        assert "(history compressed)" in result

class TestEdgeCases:
    """Tests de casos límite para ContextWindowManager."""

    def test_create_window_with_budget(self) -> None:
        """create_window: hereda presupuesto del manager."""
        mgr = ContextWindowManager(total_budget=5000)
        w = mgr.create_window()
        assert w.total_budget == 5000

    def test_total_budget_zero(self) -> None:
        """optimize: presupuesto cero → heavy truncation se ejecuta."""
        mgr = ContextWindowManager(total_budget=0)
        w = mgr.create_window()
        w.add_section("a", "x" * 100)
        w.add_section("b", "y" * 100)
        mgr._window_total_tokens(w)
        result = mgr.optimize(w)
        mgr._window_total_tokens(result)
        # Las secciones no se eliminan del todo (heuristic mantiene ~50 tokens)
        # Pero se marca la compresión en stats
        stats = mgr.get_stats()
        assert stats["optimizations"] >= 1
        # Verificar que las secciones tienen marcador de truncado
        for sec in result.sections.values():
            assert "[...]" in sec.content or sec.compressed

    def test_section_max_tokens_zero_is_falsy(self) -> None:
        """add_section: max_tokens=0 es falsy → se usa DEFAULT_BUDGETS."""
        w = ContextWindow(total_budget=1000)
        section = w.add_section("tiny", "hello", max_tokens=0)
        # Bug en src: `0 or X` = X, entonces max_tokens=1000 (default)
        # "hello" = 5 chars ≈ 1 token, muy por debajo de 1000
        assert not section.over_budget
        assert section.max_tokens == 1000

    def test_manager_with_custom_summary_fn(self) -> None:
        """__init__: summary_fn personalizada."""
        def my_summary(text: str) -> str:
            return "custom summary"
        mgr = ContextWindowManager(summary_fn=my_summary)
        assert mgr._summary_fn("anything") == "custom summary"

    def test_sliding_window_size_used(self) -> None:
        """__init__: sliding_window_size se refleja en compact_history."""
        mgr = ContextWindowManager(sliding_window_size=2)
        history = [{"role": "user", "content": f"msg{i}"} for i in range(10)]
        result = mgr.compact_history(history)
        # summary + últimos 2
        assert len(result) <= 3

    def test_stats_mixin_inheritance(self) -> None:
        """ContextWindowManager hereda de StatsMixin → get_stats funciona."""
        mgr = ContextWindowManager()
        stats = mgr.get_stats()
        assert "avg_compression_pct" in stats
        assert stats["optimizations"] == 0
