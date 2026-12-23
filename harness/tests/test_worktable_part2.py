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

from typing import Any, ClassVar

import pytest

from harness.orchestrator.worktable import (
    AGENT_PROFILES,
    AgentPosition,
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

class TestDebateEmptyAgents:
    """Manejo de lista vacia de agentes."""

    def test_debate_empty_list(self, worktable: Worktable) -> None:
        """Lista vacia retorna Compendium vacio."""
        compendium = worktable.debate(
            topic="Cualquier tema",
            agents=[],
        )
        assert isinstance(compendium, Compendium)
        assert compendium.summary == ""
        assert compendium.participants == []
        assert compendium.rounds == 0

    def test_debate_none_agents(self, worktable: Worktable) -> None:
        """agents=None usa todos los agentes definidos."""
        compendium = worktable.debate(
            topic="Tema generico",
            agents=None,
        )
        assert len(compendium.participants) == len(AGENT_PROFILES)

    def test_debate_invalid_agents(self, worktable: Worktable) -> None:
        """Agentes invalidos son filtrados."""
        compendium = worktable.debate(
            topic="Tema",
            agents=["non_existent", "soc", "also_invalid"],
        )
        assert len(compendium.participants) == 1
        assert "soc" in compendium.participants

    def test_debate_all_invalid_agents(self, worktable: Worktable) -> None:
        """Todos los agentes invalidos -> Compendium vacio."""
        compendium = worktable.debate(
            topic="Tema",
            agents=["fake1", "fake2"],
        )
        assert compendium.summary == ""
        assert compendium.participants == []

class TestAgentProfilesCompleteness:
    """Todos los perfiles tienen campos requeridos."""

    REQUIRED_FIELDS: ClassVar[list[str]] = ["name", "abbr", "description", "bias", "questions"]

    def test_all_profiles_have_required_fields(self) -> None:
        """Cada perfil en AGENT_PROFILES tiene todos los campos requeridos."""
        for agent_name, profile in AGENT_PROFILES.items():
            for field in self.REQUIRED_FIELDS:
                assert field in profile, (
                    f"Agente '{agent_name}' no tiene campo '{field}'"
                )

    def test_all_profiles_have_non_empty_name(self) -> None:
        """Campo 'name' no vacio."""
        for agent_name, profile in AGENT_PROFILES.items():
            assert profile["name"] != "", (
                f"Agente '{agent_name}' tiene name vacio"
            )

    def test_all_profiles_have_non_empty_abbr(self) -> None:
        """Campo 'abbr' no vacio."""
        for agent_name, profile in AGENT_PROFILES.items():
            assert profile["abbr"] != "", (
                f"Agente '{agent_name}' tiene abbr vacio"
            )

    def test_all_profiles_have_non_empty_description(self) -> None:
        """Campo 'description' no vacio."""
        for agent_name, profile in AGENT_PROFILES.items():
            assert profile["description"] != "", (
                f"Agente '{agent_name}' tiene description vacio"
            )

    def test_all_profiles_have_bias(self) -> None:
        """Campo 'bias' presente y no vacio."""
        for agent_name, profile in AGENT_PROFILES.items():
            assert profile["bias"] != "", (
                f"Agente '{agent_name}' tiene bias vacio"
            )

    def test_all_profiles_have_questions_list(self) -> None:
        """Campo 'questions' es una lista no vacia."""
        for agent_name, profile in AGENT_PROFILES.items():
            assert isinstance(profile["questions"], list), (
                f"Agente '{agent_name}' questions no es lista"
            )
            assert len(profile["questions"]) > 0, (
                f"Agente '{agent_name}' tiene questions vacia"
            )

    def test_profile_keys_are_strings(self) -> None:
        """Todas las claves de AGENT_PROFILES son strings."""
        for agent_name in AGENT_PROFILES:
            assert isinstance(agent_name, str)

    def test_profile_count(self) -> None:
        """Numero esperado de perfiles (13)."""
        assert len(AGENT_PROFILES) == 13, (
            f"Se esperaban 13 perfiles, hay {len(AGENT_PROFILES)}"
        )

    def test_known_agents_present(self) -> None:
        """Agentes clave estan presentes."""
        known = {
            "soc", "coupling", "cohesion", "resilience",
            "scalability", "observability", "clean_code",
            "maintainability", "testability", "interoperability",
            "security", "devops", "tradeoffs",
        }
        assert set(AGENT_PROFILES.keys()) == known, (
            f"Diferencia: {set(AGENT_PROFILES.keys()) ^ known}"
        )

class TestGetLog:
    """Log del debate."""

    def test_log_initial_empty(self, worktable: Worktable) -> None:
        """Log inicial vacio."""
        assert worktable.get_log() == []

    def test_log_after_debate(self, worktable: Worktable) -> None:
        """Log tiene entradas tras debate."""
        worktable.debate(
            topic="API REST",
            agents=["soc", "coupling", "security"],
        )
        log = worktable.get_log()
        assert len(log) > 0

    def test_log_entry_structure(self, worktable: Worktable) -> None:
        """Cada entrada de log tiene round, agent, type, content."""
        worktable.debate(
            topic="Sistema de pagos",
            agents=["soc", "coupling"],
        )
        log = worktable.get_log()
        for entry in log:
            assert "round" in entry
            assert "agent" in entry
            assert "type" in entry
            assert "content" in entry
            assert isinstance(entry["round"], int)
            assert isinstance(entry["agent"], str)
            assert isinstance(entry["type"], str)
            assert isinstance(entry["content"], dict)

    def test_log_round_types(self, worktable: Worktable) -> None:
        """Log contiene los tipos de ronda esperados."""
        worktable.debate(
            topic="Microservicios vs monolitos",
            agents=["soc", "coupling", "cohesion"],
        )
        log = worktable.get_log()
        types = {entry["type"] for entry in log}
        assert "opening" in types
        assert "critique" in types
        assert "refinement" in types

    def test_log_round_numbers(self, worktable: Worktable) -> None:
        """Rondas en el log son 1, 2, 3."""
        worktable.debate(
            topic="Arquitectura limpia",
            agents=["soc", "coupling"],
        )
        log = worktable.get_log()
        rounds = {entry["round"] for entry in log}
        assert rounds == {1, 2, 3}

    def test_log_agent_coverage(self, worktable: Worktable) -> None:
        """Todos los agentes aparecen en el log."""
        selected = ["soc", "resilience", "observability"]
        worktable.debate(
            topic="Sistema de tracing",
            agents=selected,
        )
        log = worktable.get_log()
        logged_agents = {entry["agent"] for entry in log}
        for a in selected:
            assert a in logged_agents, f"Agente {a} no aparece en log"

    def test_log_content_opening(self, worktable: Worktable) -> None:
        """Entradas de tipo opening tienen content con stance y arguments."""
        log = worktable.get_log()
        if not log:
            worktable.debate(
                topic="Test",
                agents=["soc"],
            )
            log = worktable.get_log()
        opening_entries = [e for e in log if e["type"] == "opening"]
        if opening_entries:
            content = opening_entries[0]["content"]
            assert "stance" in content
            assert "arguments" in content

    def test_log_immutable(self, worktable: Worktable) -> None:
        """get_log devuelve una copia (no la referencia interna)."""
        worktable.debate(
            topic="Tema",
            agents=["soc"],
        )
        log1 = worktable.get_log()
        log1.append({"extra": "data"})
        log2 = worktable.get_log()
        assert len(log1) != len(log2)  # log1 fue modificado, log2 no

class TestDebate3Rounds:
    """Debate completo con 3 rondas (comportamiento por defecto)."""

    def test_debate_3_rounds_default(self, worktable: Worktable) -> None:
        """Debate sin especificar rounds usa 3 rondas."""
        compendium = worktable.debate(
            topic="Disenar API REST",
            agents=["soc", "coupling"],
        )
        assert compendium.rounds == 3

    def test_debate_3_rounds_explicit(self, worktable: Worktable) -> None:
        """Debate con rounds=3 explicitamente."""
        compendium = worktable.debate(
            topic="Disenar API REST",
            agents=["soc", "coupling"],
            rounds=3,
        )
        assert compendium.rounds == 3

    def test_debate_3_rounds_full_positions(self) -> None:
        """Posiciones completas tras 3 rondas: arguments, concerns, vote."""
        wt = Worktable()
        wt.debate(
            topic="Arquitectura de software",
            agents=["soc", "coupling", "cohesion"],
            rounds=3,
        )
        positions = wt.get_positions()
        for agent_name, pos in positions.items():
            assert len(pos.arguments) > 0, f"{agent_name} sin arguments"
            assert len(pos.concerns) > 0, f"{agent_name} sin concerns"
            assert pos.vote != "abstencion", f"{agent_name} sin voto"

    def test_debate_3_rounds_log_complete(self, worktable: Worktable) -> None:
        """Log completo con opening, critique y refinement."""
        worktable.debate(
            topic="CQRS + Event Sourcing",
            agents=["soc", "cohesion", "scalability"],
            rounds=3,
        )
        log = worktable.get_log()
        types_by_round = {}
        for entry in log:
            types_by_round.setdefault(entry["round"], set()).add(entry["type"])
        assert 1 in types_by_round  # opening
        assert 2 in types_by_round  # critique
        assert 3 in types_by_round  # refinement

def _make_tracking_dispatch(call_log: list) -> Any:
    """Crea un dispatch que registra (agente, ronda) y vota aceptar."""
    def tracking_dispatch(
        agent: str,
        topic: str,
        round_type: DebateRound,
        profile: dict[str, Any],
        **kwargs: Any,
    ) -> dict[str, Any]:
        """Registra la llamada y retorna posicion de prueba a favor."""
        call_log.append((agent, round_type.value))
        return {
            "stance": "a favor",
            "arguments": [f"{agent}: argumento"],
            "concerns": [f"{agent}: preocupacion"],
            "vote": "aceptar",
        }

    return tracking_dispatch


class TestCustomDispatch:
    """Worktable con funcion de dispatch personalizada."""

    def test_custom_dispatch_all_aceptar(self, custom_dispatch: Any) -> None:
        """Dispatch personalizado que siempre vota 'aceptar'."""
        wt = Worktable(dispatch_fn=custom_dispatch)
        compendium = wt.debate(
            topic="API REST",
            agents=["soc", "coupling", "cohesion"],
        )
        # Nuestro custom_dispatch siempre vota "aceptar"
        for agent_name in ["soc", "coupling", "cohesion"]:
            pos = wt.get_positions()[agent_name]
            assert pos.vote == "aceptar"
        # Summary debe ser COMPENDIO APROBADO
        assert "APROBADO" in compendium.summary

    def test_custom_dispatch_overrides_mock(self) -> None:
        """dispatch_fn personalizado reemplaza al mock."""
        call_log: list = []
        wt = Worktable(dispatch_fn=_make_tracking_dispatch(call_log))
        wt.debate(
            topic="Test",
            agents=["soc", "coupling"],
            rounds=2,
        )
        # Verificar que se llamo a nuestro dispatch
        assert len(call_log) > 0
        assert call_log[0][0] == "soc"
        assert call_log[0][1] == "opening"
        assert call_log[1][0] == "coupling"
        assert call_log[1][1] == "opening"

class TestEdgeCases:
    """Casos borde adicionales."""

    def test_debate_with_empty_topic(self, worktable: Worktable) -> None:
        """Topic vacio no debe romper el debate."""
        compendium = worktable.debate(
            topic="",
            agents=["soc", "coupling"],
        )
        assert isinstance(compendium, Compendium)
        assert compendium.participants == ["soc", "coupling"]

    def test_debate_with_very_long_topic(self, worktable: Worktable) -> None:
        """Topic muy largo se maneja sin errores."""
        long_topic = "Disenar " + "muy " * 100 + "larga"
        compendium = worktable.debate(
            topic=long_topic,
            agents=["soc"],
        )
        assert isinstance(compendium, Compendium)
        assert len(compendium.participants) == 1

    def test_multiple_debates_independent(self) -> None:
        """Debates multiples no contaminan estados."""
        wt = Worktable()
        wt.debate("Tema A", agents=["soc"])
        log1 = wt.get_log()
        wt.debate("Tema B", agents=["coupling"])
        log2 = wt.get_log()
        # Cada debate tiene su propio log
        assert len(log1) > 0
        assert len(log2) > 0
        # El segundo debate reseteo el estado
        assert len(wt.get_positions()) == 1
        assert "coupling" in wt.get_positions()

    def test_agent_position_dataclass(self) -> None:
        """AgentPosition creado con valores por defecto."""
        pos = AgentPosition(agent_name="test_agent")
        assert pos.agent_name == "test_agent"
        assert pos.stance == "neutral"
        assert pos.arguments == []
        assert pos.concerns == []
        assert pos.vote == "abstencion"
