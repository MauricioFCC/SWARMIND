"""Tests para el sistema de instintos (InstinctSystem).

Cubre: creacion, aprendizaje, evocacion, estadisticas y casos borde.
Sigue los principios de TDAD con Property-Based Testing donde aplica.
"""


from __future__ import annotations

from unittest.mock import patch

import pytest

from harness.orchestrator.instincts import InstinctSystem


@pytest.fixture
def instinct_system() -> InstinctSystem:
    """Fixture que provee un InstinctSystem vacio para cada test."""
    return InstinctSystem()


@pytest.fixture
def populated_system(instinct_system: InstinctSystem) -> InstinctSystem:
    """Fixture con instintos pre-cargados para tests de integracion."""
    system = instinct_system
    system.learn("cache_hit", "cache", "usar cache compartida", "optimizacion")
    system.learn("error_retry", "timeout", "reintentar con backoff", "resiliencia")
    system.learn("security_check", "vulnerabilidad", "escanear dependencias", "seguridad")
    return system


class TestInstinctLogging:
    """Tests de logging del sistema de instintos."""

    def test_learn_logs_info(self, instinct_system: InstinctSystem) -> None:
        """Verifica que learn registra un log informativo.

        Args:
            instinct_system: Sistema vacio.

        Returns:
            None. Asserts que se llamo a logger.info.
        """
        with patch("harness.orchestrator.instincts.logger") as mock_logger:
            instinct_system.learn("test", "pattern", "action", "ctx")
            mock_logger.info.assert_called_once()

    def test_recall_logs_debug(self, populated_system: InstinctSystem) -> None:
        """Verifica que recall registra un log de debug.

        Args:
            populated_system: Sistema con instintos.

        Returns:
            None. Asserts que se llamo a logger.debug.
        """
        with patch("harness.orchestrator.instincts.logger") as mock_logger:
            populated_system.recall("timeout en la conexion")
            mock_logger.debug.assert_called()

    def test_no_match_logs_debug(self, populated_system: InstinctSystem) -> None:
        """Sin coincidencia debe loggear debug tambien.

        Args:
            populated_system: Sistema con instintos.

        Returns:
            None. Asserts que se llama a logger.debug.
        """
        with patch("harness.orchestrator.instincts.logger") as mock_logger:
            populated_system.recall("sin coincidencia")
            mock_logger.debug.assert_called()
