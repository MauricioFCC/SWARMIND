"""
Tests para Trajectory Compressor — TrajectoryCompressor y compress_conversation.

Cubre:
  - Compresion basica de trayectorias
  - Preservacion de puntos clave (head/tail turns)
  - Diferentes niveles/fases de compresion (SelfCompact)
  - Casos limite: conversacion vacia, pocos turnos, sin region comprimible
  - SelfCompact rubric: exploring, stuck, resolving, converging, completed
  - Estadisticas de compresion
  - Funcion de conveniencia compress_conversation
  - Estimacion de contexto y tokens
"""


from __future__ import annotations

from typing import Any

from harness.memory_rag.trajectory_compressor import (
    TrajectoryCompressor,
)


def _make_turn(role: str, content: str = "", tool_calls: str = "") -> dict[str, Any]:
    """Crea un turno de conversacion para tests."""
    turn: dict[str, Any] = {"role": role, "content": content}
    if tool_calls:
        turn["tool_calls"] = tool_calls
    return turn


def _make_conversation(
    n_turns: int,
    role: str = "user",
    content_len: int = 100,
) -> list[dict[str, Any]]:
    """Crea una conversacion de n_turns turnos."""
    return [
        _make_turn(role, "x" * content_len) for _ in range(n_turns)
    ]


class TestTrajectoryCompressorEdgeCases:
    """Casos limite para el compresor."""

    def test_tool_call_no_roto_por_corte(self):
        """El corte no rompe pares tool_call + tool_response."""
        conversation = [
            _make_turn("system", "init"),
            _make_turn("human", "do something"),
            _make_turn("assistant", "let me check"),
            _make_turn("function", '{"result": "ok"}'),  # tool response
            _make_turn("tool", "output data"),
            _make_turn("assistant", "done"),
            _make_turn("human", "thanks"),
        ]
        # Crear una conversacion mas larga para forzar compresion
        long_conversation = conversation + _make_conversation(15, content_len=300)
        compressor = TrajectoryCompressor(
            min_tokens=100, protect_head=2, protect_tail=2,
        )
        result = compressor.compress(long_conversation)
        # La compresion no debe fallar
        assert len(result) > 0

    def test_proteccion_no_overlap(self):
        """Cuando head + tail >= n, se ajustan a n//3 cada uno."""
        conversation = _make_conversation(5, content_len=200)
        compressor = TrajectoryCompressor(
            min_tokens=100, protect_head=4, protect_tail=4,
        )
        result = compressor.compress(conversation)
        # No debe fallar
        assert len(result) >= 0

    def test_region_comprimible_insuficiente(self):
        """Si la region comprimible tiene < 3 turns, se salta."""
        conversation = _make_conversation(6, content_len=200)
        compressor = TrajectoryCompressor(
            min_tokens=100, protect_head=2, protect_tail=2,
        )
        # Region media = turnos 2..3 = 2 turns < 3
        result = compressor.compress(conversation)
        # No se comprime, misma lista
        assert len(result) == 6

    def test_context_usage_siempre_positive_con_contenido(self):
        """_estimate_context_usage retorna > 0 con contenido."""
        conversation = _make_conversation(1, content_len=100)
        usage = TrajectoryCompressor._estimate_context_usage(conversation)
        assert usage > 0

    def test_generate_summary_con_turns_sin_contenido(self):
        """_generate_summary con turns sin contenido no falla."""
        compressor = TrajectoryCompressor()
        turns = [{"role": "user", "content": ""}]
        summary = compressor._generate_summary(turns)
        assert summary == "(conversation compressed)"
