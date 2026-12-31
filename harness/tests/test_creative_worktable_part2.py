"""
Tests para CreativeWorktable — Pipeline divergente/convergente (ReDNA).

Verifica:
  - Fase divergente genera ideas correctamente
  - Fase convergente selecciona bajo restricciones
  - Fase de integracion produce propuesta
  - Debate completo en modo creativo
  - Casos borde (sin ideas seleccionadas)
  - Configuracion personalizada
  - Rango de novedad y factibilidad
"""


from __future__ import annotations

import pytest

from harness.orchestrator.worktable import (
    CreativeIdea,
    CreativePhase,
    CreativeWorktable,
)


@pytest.fixture
def creative() -> CreativeWorktable:
    """CreativeWorktable con configuracion por defecto."""
    return CreativeWorktable()


def _sample_ideas() -> list[CreativeIdea]:
    """Construye la lista de ideas de prueba para las fases creative."""
    specs = [
        ("API REST con GraphQL hybrido", "builder", 0.8, 0.7),
        ("Cache predictivo con ML", "scientist", 0.9, 0.3),
        ("Arquitectura serverless nativa", "guardian", 0.6, 0.8),
        ("Base de datos vectorial embebida", "evolve", 0.7, 0.5),
        ("Autenticacion biometrica descentralizada", "builder", 0.4, 0.2),
    ]
    return [
        CreativeIdea(
            content=content,
            agent=agent,
            phase=CreativePhase.DIVERGENT,
            novelty=novelty,
            feasibility=feasibility,
        )
        for content, agent, novelty, feasibility in specs
    ]


@pytest.fixture
def sample_ideas() -> list[CreativeIdea]:
    """Lista de ideas de prueba para fase convergente e integracion."""
    return _sample_ideas()


class TestNoveltyFeasibilityRange:
    """Novedad y factibilidad siempre en rango [0, 1]."""

    def test_novelty_in_range_multiple_calls(self) -> None:
        """Multiples llamadas generan novedades en rango."""
        cw = CreativeWorktable()
        for _ in range(5):
            ideas = cw.divergent_phase("Test")
            for idea in ideas:
                assert 0.0 <= idea.novelty <= 1.0

    def test_feasibility_in_range_multiple_calls(self) -> None:
        """Multiples llamadas generan factibilidades en rango."""
        cw = CreativeWorktable()
        for _ in range(5):
            ideas = cw.divergent_phase("Test")
            for idea in ideas:
                assert 0.0 <= idea.feasibility <= 1.0

    def test_novelty_variation(self) -> None:
        """Novedad varia entre ideas de un mismo ciclo."""
        cw = CreativeWorktable()
        ideas = cw.divergent_phase("Topic")
        novelties = [i.novelty for i in ideas]
        # Debe haber al menos dos valores distintos (no todos iguales)
        assert len(set(novelties)) >= 2 or len(ideas) == 1, (
            "Se espera variedad en novedad entre ideas"
        )

    def test_feasibility_variation(self) -> None:
        """Factibilidad varia entre ideas de un mismo ciclo."""
        cw = CreativeWorktable()
        ideas = cw.divergent_phase("Topic")
        feasibilities = [i.feasibility for i in ideas]
        assert len(set(feasibilities)) >= 2 or len(ideas) == 1, (
            "Se espera variedad en factibilidad entre ideas"
        )

    def test_no_negative_values(self) -> None:
        """Novedad y factibilidad nunca son negativos."""
        cw = CreativeWorktable()
        ideas = cw.divergent_phase("Test")
        for idea in ideas:
            assert idea.novelty >= 0.0
            assert idea.feasibility >= 0.0

    def test_no_values_exceeding_one(self) -> None:
        """Novedad y factibilidad nunca exceden 1.0."""
        cw = CreativeWorktable()
        ideas = cw.divergent_phase("Test")
        for idea in ideas:
            assert idea.novelty <= 1.0
            assert idea.feasibility <= 1.0
