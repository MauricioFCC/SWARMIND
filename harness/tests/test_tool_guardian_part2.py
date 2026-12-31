"""Tests para ToolGuardian — seguridad declarativa de tools (arXiv:2607.21835)."""


from __future__ import annotations

import pytest

from harness.orchestrator.tool_guardian import (
    ToolGuardian,
    ToolRiskLevel,
)


@pytest.fixture
def guardian() -> ToolGuardian:
    """ToolGuardian con politicas por defecto."""
    return ToolGuardian()


@pytest.fixture
def strict_guardian() -> ToolGuardian:
    """ToolGuardian en modo estricto."""
    return ToolGuardian(strict_mode=True)


class TestEdgeCases:
    """Casos limite adicionales."""

    def test_validate_case_insensitive(self, guardian: ToolGuardian) -> None:
        """La validacion debe ser case-insensitive para acciones."""
        assert guardian.validate_tool_call("filesystem", "READ") is True
        assert guardian.validate_tool_call("filesystem", "DELETE") is False

    def test_validate_none_args(self, guardian: ToolGuardian) -> None:
        """args=None no debe causar error."""
        assert guardian.validate_tool_call("filesystem", "read", None) is True

    def test_analyze_tool_none_code(self, guardian: ToolGuardian) -> None:
        """analyze_tool con None debe retornar SAFE sin error."""
        assert guardian.analyze_tool("test", "") == ToolRiskLevel.SAFE

    def test_multiple_strict_mode_reject(self, strict_guardian: ToolGuardian) -> None:
        """Modo estricto debe rechazar acciones no listadas explicitamente."""
        # 'walk' no esta en filesystem policies
        assert strict_guardian.validate_tool_call("filesystem", "walk") is False
