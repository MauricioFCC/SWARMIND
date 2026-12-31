"""
Tests para Worktable — Mesa de Trabajo multi-agente.

Verifica:
  - Inicializacion correcta del Worktable
  - Debate con todos los agentes y subconjuntos
  - Estructura del Compendium
  - Dispatch simulado (modo offline)
  - Diferentes configuraciones de rondas (1, 2, 3)
  - Manejo de lista vacia de agentes
  - Completitud de perfiles de agente
  - Log del debate
"""

from __future__ import annotations

from typing import Any

import pytest

from harness.orchestrator.worktable import (
    AGENT_PROFILES,
    Compendium,
    DebateRound,
    Worktable,
)


@pytest.fixture
def worktable() -> Worktable:
    """Worktable instance with default mock dispatch (modo offline)."""
    return Worktable()

@pytest.fixture
def custom_dispatch() -> dict[str, Any]:
    """Factory for a deterministic dispatch function."""
    def _dispatch(
        agent: str,
        topic: str,
        round_type: DebateRound,
        profile: dict[str, Any],
        **kwargs: Any,
    ) -> dict[str, Any]:
        if round_type == DebateRound.OPENING:
            return {
                "stance": "a favor",
                "arguments": [
                    f"{profile['abbr']}: Argumento principal para {topic}",
                    f"Recomiendo: {profile['bias'][:80]}",
                ],
            }
        elif round_type == DebateRound.CRITIQUE:
            other_agents = kwargs.get("other_agents", [])
            concerns = [
                f"Preocupacion sobre {AGENT_PROFILES.get(o, {}).get('abbr', o)}"
                for o in other_agents[:2]
            ]
            return {"concerns": concerns}
        else:
            return {
                "arguments": [f"{profile['abbr']}: Propuesta refinada"],
                "vote": "aceptar",
            }
    return _dispatch

class TestInit:
    """Worktable inicializa correctamente."""

    def test_init_default(self) -> None:
        """Worktable sin argumentos usa mock_dispatch."""
        wt = Worktable()
        assert wt._dispatch is not None
        assert wt._dispatch.__name__ == "_mock_dispatch"
        assert wt._positions == {}
        assert wt._round == 0
        assert wt._log == []

    def test_init_with_custom_dispatch(self, custom_dispatch: Any) -> None:
        """Worktable con dispatch personalizado."""
        wt = Worktable(dispatch_fn=custom_dispatch)
        assert wt._dispatch is not None
        assert wt._dispatch is custom_dispatch

    def test_init_positions_empty(self) -> None:
        """Posiciones inicialmente vacias."""
        wt = Worktable()
        assert wt.get_positions() == {}

    def test_init_log_empty(self) -> None:
        """Log inicialmente vacio."""
        wt = Worktable()
        assert wt.get_log() == []

class TestDebateAllAgents:
    """Debate utilizando todos los agentes definidos."""

    def test_debate_all_agents_default(self, worktable: Worktable) -> None:
        """Debate con todos los agentes (default) y 3 rondas."""
        compendium = worktable.debate(
            topic="Disenar API REST para pagos",
        )
        assert isinstance(compendium, Compendium)
        assert len(compendium.participants) == len(AGENT_PROFILES)
        assert compendium.rounds == 3
        assert compendium.summary != ""

    def test_debate_all_agents_fields(self, worktable: Worktable) -> None:
        """Compendio con todos los agentes tiene campos poblados."""
        compendium = worktable.debate(
            topic="Arquitectura de microservicios",
        )
        # Todos los agentes participaron
        for agent_name in AGENT_PROFILES:
            assert agent_name in compendium.participants, (
                f"Agente {agent_name} no esta en participantes"
            )
        # Hay trade-offs identificados
        assert len(compendium.trade_offs) > 0
        # Hay agreement o recommendations
        has_content = (
            len(compendium.agreements) > 0
            or len(compendium.recommendations) > 0
        )
        assert has_content, "Debe haber agreements o recommendations"

    def test_debate_all_agents_positions(self, worktable: Worktable) -> None:
        """Despues del debate, todos los agentes tienen posiciones."""
        worktable.debate(
            topic="Sistema de notificaciones en tiempo real",
        )
        positions = worktable.get_positions()
        assert len(positions) == len(AGENT_PROFILES)
        for agent_name in AGENT_PROFILES:
            pos = positions.get(agent_name)
            assert pos is not None, f"Agente {agent_name} sin posicion"
            assert pos.agent_name == agent_name
            # Debe tener argumentos (ronda 1)
            assert len(pos.arguments) > 0, f"{agent_name} no tiene argumentos"
            # Debe tener vote (ronda 3)
            assert pos.vote in ("aceptar", "rechazar", "abstencion")

class TestDebateSubset:
    """Debate con solo algunos agentes."""

    def test_debate_three_agents(self, worktable: Worktable) -> None:
        """Debate con solo 3 agentes especificos."""
        selected = ["soc", "coupling", "cohesion"]
        compendium = worktable.debate(
            topic="Disenar modulo de autenticacion",
            agents=selected,
        )
        assert len(compendium.participants) == 3
        for a in selected:
            assert a in compendium.participants
        # Solo los seleccionados
        assert all(a in selected for a in compendium.participants)

    def test_debate_two_agents(self, worktable: Worktable) -> None:
        """Debate con solo 2 agentes."""
        selected = ["security", "scalability"]
        compendium = worktable.debate(
            topic="Arquitectura cloud-native",
            agents=selected,
        )
        assert len(compendium.participants) == 2
        assert "security" in compendium.participants
        assert "scalability" in compendium.participants

    def test_debate_single_agent(self, worktable: Worktable) -> None:
        """Debate con 1 solo agente (caso borde)."""
        compendium = worktable.debate(
            topic="Decicion simple",
            agents=["clean_code"],
        )
        assert len(compendium.participants) == 1
        assert compendium.participants[0] == "clean_code"
        assert compendium.rounds == 3

    def test_debate_subset_positions(self, worktable: Worktable) -> None:
        """Solo los agentes seleccionados tienen posiciones."""
        selected = ["resilience", "observability", "testability"]
        worktable.debate(
            topic="Sistema de monitoreo",
            agents=selected,
        )
        positions = worktable.get_positions()
        assert len(positions) == 3
        for a in selected:
            assert a in positions

class TestCompendiumStructure:
    """Compendio tiene los campos correctos."""

    def test_compendium_defaults(self) -> None:
        """Compendium con valores por defecto."""
        comp = Compendium()
        assert comp.summary == ""
        assert comp.agreements == []
        assert comp.trade_offs == []
        assert comp.rejected == []
        assert comp.recommendations == []
        assert comp.participants == []
        assert comp.rounds == 0

    def test_compendium_after_debate(self, worktable: Worktable) -> None:
        """Compendium post-debate tiene todos los campos poblados."""
        comp = worktable.debate(
            topic="Disenar gateway de pagos",
            agents=["soc", "security", "scalability"],
        )
        assert isinstance(comp.summary, str)
        assert len(comp.summary) > 0
        assert isinstance(comp.agreements, list)
        assert isinstance(comp.trade_offs, list)
        assert isinstance(comp.rejected, list)
        assert isinstance(comp.recommendations, list)
        assert isinstance(comp.participants, list)
        assert isinstance(comp.rounds, int)

    def test_compendium_summary_format(self, worktable: Worktable) -> None:
        """Summary comienza con COMPENDIO."""
        comp = worktable.debate(
            topic="Disenar API REST",
            agents=["soc", "coupling", "cohesion"],
        )
        assert comp.summary.startswith("COMPENDIO "), (
            f"Summary debe empezar con 'COMPENDIO': {comp.summary}"
        )

    def test_compendium_trade_offs_structure(self, worktable: Worktable) -> None:
        """Cada trade-off tiene from y concern."""
        comp = worktable.debate(
            topic="Base de datos distribuida",
            agents=["soc", "coupling", "scalability", "resilience"],
        )
        for to in comp.trade_offs:
            assert "from" in to, f"Trade-off sin 'from': {to}"
            assert "concern" in to, f"Trade-off sin 'concern': {to}"
            assert isinstance(to["from"], str)
            assert isinstance(to["concern"], str)

    def test_compendium_participants_unique(self, worktable: Worktable) -> None:
        """Participantes no tienen duplicados."""
        comp = worktable.debate(
            topic="Sistema de colas",
            agents=["soc", "coupling", "cohesion"],
        )
        assert len(comp.participants) == len(set(comp.participants))

class TestMockDispatch:
    """Dispatch simulado funciona correctamente."""

    def test_mock_dispatch_opening(self) -> None:
        """Mock dispatch en ronda OPENING devuelve stance y arguments."""
        wt = Worktable()
        profile = AGENT_PROFILES["soc"]
        response = wt._mock_dispatch(
            agent="soc",
            topic="Disenar API REST",
            round_type=DebateRound.OPENING,
            profile=profile,
        )
        assert "stance" in response
        assert response["stance"] in ("a favor", "en contra")
        assert "arguments" in response
        assert len(response["arguments"]) >= 1
        # Stance basado en len(topic) % 2
        assert response["stance"] == "a favor"  # len("Disenar API REST") % 2 == 0

    def test_mock_dispatch_opening_odd_topic(self) -> None:
        """Topic con longitud impar -> stance 'en contra'."""
        wt = Worktable()
        profile = AGENT_PROFILES["coupling"]
        response = wt._mock_dispatch(
            agent="coupling",
            topic="ABC",  # len=3 -> impar
            round_type=DebateRound.OPENING,
            profile=profile,
        )
        assert response["stance"] == "en contra"

    def test_mock_dispatch_critique(self) -> None:
        """Mock dispatch en ronda CRITIQUE devuelve concerns."""
        wt = Worktable()
        profile = AGENT_PROFILES["security"]
        response = wt._mock_dispatch(
            agent="security",
            topic="Disenar API",
            round_type=DebateRound.CRITIQUE,
            profile=profile,
            other_agents=["soc", "coupling", "cohesion"],
        )
        assert "concerns" in response
        assert len(response["concerns"]) >= 1
        assert any("Preocupacion" in c for c in response["concerns"])

    def test_mock_dispatch_critique_no_others(self) -> None:
        """Critique sin other_agents devuelve lista vacia."""
        wt = Worktable()
        profile = AGENT_PROFILES["testability"]
        response = wt._mock_dispatch(
            agent="testability",
            topic="Disenar API",
            round_type=DebateRound.CRITIQUE,
            profile=profile,
        )
        assert response == {"concerns": []}

    def test_mock_dispatch_refinement(self) -> None:
        """Mock dispatch en ronda REFINEMENT devuelve arguments y vote."""
        wt = Worktable()
        profile = AGENT_PROFILES["clean_code"]
        response = wt._mock_dispatch(
            agent="clean_code",
            topic="Disenar API",
            round_type=DebateRound.REFINEMENT,
            profile=profile,
        )
        assert "arguments" in response
        assert "vote" in response
        assert response["vote"] in ("aceptar", "rechazar")
        # clean_code tiene len par (10) -> aceptar
        assert response["vote"] == "aceptar"

    def test_mock_dispatch_refinement_reject(self) -> None:
        """Agente con nombre impar -> voto rechazar."""
        wt = Worktable()
        profile = AGENT_PROFILES["soc"]  # len=3 -> impar
        response = wt._mock_dispatch(
            agent="soc",
            topic="Disenar API",
            round_type=DebateRound.REFINEMENT,
            profile=profile,
        )
        assert response["vote"] == "rechazar"

    def test_mock_dispatch_profile_fields(self) -> None:
        """Dispatch usa profile.bias y profile.questions correctamente."""
        wt = Worktable()
        profile = AGENT_PROFILES["resilience"]
        response = wt._mock_dispatch(
            agent="resilience",
            topic="Sistema critico",
            round_type=DebateRound.OPENING,
            profile=profile,
        )
        args = response["arguments"]
        assert any("Resilience" in a for a in args)
        assert any("redundancia" in a.lower() or "fallos" in a.lower() for a in args)

class TestDebate1Round:
    """Debate con solo 1 ronda (solo postura inicial)."""

    def test_debate_1_round_basic(self, worktable: Worktable) -> None:
        """Debate con rounds=1 solo ejecuta ronda de apertura."""
        compendium = worktable.debate(
            topic="Disenar cache distribuido",
            agents=["soc", "coupling", "scalability"],
            rounds=1,
        )
        assert compendium.rounds == 1
        assert compendium.summary != ""

    def test_debate_1_round_no_critique(self) -> None:
        """Con 1 ronda, no hay concerns (critica no se ejecuta)."""
        wt = Worktable()
        wt.debate(
            topic="Sistema simple",
            agents=["soc", "coupling"],
            rounds=1,
        )
        positions = wt.get_positions()
        for agent_name, pos in positions.items():
            assert pos.concerns == [], (
                f"{agent_name} no deberia tener concerns con 1 ronda"
            )
            assert pos.vote == "abstencion", (
                f"{agent_name} no deberia tener voto con 1 ronda"
            )

    def test_debate_1_round_log_length(self, worktable: Worktable) -> None:
        """Log debe tener solo entradas de ronda 1."""
        worktable.debate(
            topic="Monolito vs microservicios",
            agents=["soc", "cohesion", "maintainability"],
            rounds=1,
        )
        log = worktable.get_log()
        assert all(entry["round"] == 1 for entry in log)
        assert all(entry["type"] == "opening" for entry in log)

    def test_debate_1_round_positions_have_arguments(self, worktable: Worktable) -> None:
        """Posiciones tras 1 ronda tienen argumentos pero no concerns."""
        worktable.debate(
            topic="Elegir base de datos",
            agents=["soc", "scalability"],
            rounds=1,
        )
        positions = worktable.get_positions()
        for pos in positions.values():
            assert len(pos.arguments) > 0
            assert pos.concerns == []
            assert pos.vote == "abstencion"

class TestDebate2Rounds:
    """Debate con 2 rondas (apertura + critica)."""

    def test_debate_2_rounds_basic(self, worktable: Worktable) -> None:
        """Debate con rounds=2 ejecuta apertura + critica."""
        compendium = worktable.debate(
            topic="Disenar API GraphQL",
            agents=["soc", "coupling", "interoperability"],
            rounds=2,
        )
        assert compendium.rounds == 2

    def test_debate_2_rounds_has_concerns(self) -> None:
        """Con 2 rondas, los agentes tienen concerns (critica)."""
        wt = Worktable()
        wt.debate(
            topic="Arquitectura hexagonal",
            agents=["soc", "coupling", "cohesion"],
            rounds=2,
        )
        positions = wt.get_positions()
        for agent_name, pos in positions.items():
            assert len(pos.concerns) > 0, (
                f"{agent_name} deberia tener concerns con 2 rondas"
            )

    def test_debate_2_rounds_no_vote(self) -> None:
        """Con 2 rondas, no hay voto (refinamiento no se ejecuta)."""
        wt = Worktable()
        wt.debate(
            topic="Patron CQRS",
            agents=["soc", "coupling"],
            rounds=2,
        )
        positions = wt.get_positions()
        for agent_name, pos in positions.items():
            assert pos.vote == "abstencion", (
                f"{agent_name} no deberia tener voto con 2 rondas"
            )

    def test_debate_2_rounds_log_types(self, worktable: Worktable) -> None:
        """Log debe tener entradas de tipo opening y critique."""
        worktable.debate(
            topic="Event sourcing",
            agents=["soc", "scalability", "resilience"],
            rounds=2,
        )
        log = worktable.get_log()
        types = [entry["type"] for entry in log]
        assert "opening" in types
        assert "critique" in types
        assert "refinement" not in types
