"""
Tests de propiedad (Property-Based Testing) para modulos core.

Usa Hypothesis para verificar invariantes de:
  - semantic_cache.py (CacheEntry, SemanticCache, ShapedCache)
  - token_optimizer.py (build_dag, estimate_speedup, structured_prompt)

Technicas: TDAD (Test-Driven AI Agent Definition), PaCoRe (parallel reasoning),
           PROBE/AdverTest (adversarial loop), Cache-Shape Discipline.

Regla: Cada test explora el espacio de entrada con Hypothesis para encontrar
       contraejemplos que violen las propiedades declaradas.
"""


from __future__ import annotations

from typing import Any

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule

settings.register_profile(
    "swarmind_suppress_executors",
    suppress_health_check=[HealthCheck.differing_executors],
)


settings.load_profile("swarmind_suppress_executors")




from harness.orchestrator.token_optimizer import (
    OutputFormat,
    TokenBudgetManager,
    structured_prompt,
)

_text_strategy = st.text(min_size=1, max_size=200, alphabet=st.characters(
    whitelist_categories=("Lu", "Ll", "Nd", "Zs", "P"),
))


_non_empty_text = st.text(min_size=1, max_size=200, alphabet=st.characters(
    whitelist_categories=("Lu", "Ll", "Nd", "Zs", "P"),
))


_prompt_strategy = st.text(min_size=1, max_size=100)


_response_strategy = st.text(min_size=1, max_size=200)  # >=1 porque el cache rechaza respuestas vacias


_agent_role_strategy = st.sampled_from(["*", "builder", "scientist", "guardian", "quality-gate"])


_threshold_strategy = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)


_positive_int = st.integers(min_value=1, max_value=1000)


_task_id_list = st.lists(
    st.integers(min_value=1, max_value=100), min_size=1, max_size=10,
)


class TokenBudgetMachine(RuleBasedStateMachine):
    """
    Maquina de estados para TokenBudgetManager.
    
    Modela el ciclo de vida: registrar agentes, gastar tokens,
    verificar que el presupuesto nunca sea negativo.
    """

    def __init__(self) -> None:
        super().__init__()
        self.mgr = TokenBudgetManager(total_budget=10_000)
        self._agents: list[str] = []

    @rule(agent_name=st.text(min_size=1, max_size=20), priority=st.integers(min_value=1, max_value=10))
    def register_agent(self, agent_name: str, priority: int) -> None:
        """Registrar un agente con prioridad."""
        self.mgr.register_agent(agent_name, priority=priority)
        self._agents.append(agent_name)

    @rule(
        agent_name=st.text(min_size=1, max_size=20),
        tokens=st.integers(min_value=1, max_value=500),
    )
    def spend_tokens(self, agent_name: str, tokens: int) -> None:
        """Gastar tokens de un agente."""
        self.mgr.spend(agent_name, tokens)

    @invariant()
    def never_negative_remaining(self) -> None:
        """Invariante: remaining nunca debe ser negativo para ningun agente."""
        stats = self.mgr.get_stats()
        for agent_name, data in stats["agents"].items():
            assert data["remaining"] >= 0, (
                f"Agent {agent_name} tiene remaining negativo: {data['remaining']}"
            )

    @invariant()
    def usage_pct_never_exceeds_100(self) -> None:
        """Invariante: usage_pct nunca debe exceder 100%."""
        stats = self.mgr.get_stats()
        for agent_name, data in stats["agents"].items():
            assert data["usage_pct"] <= 100.0, (
                f"Agent {agent_name} tiene usage_pct={data['usage_pct']} > 100"
            )

    @invariant()
    def total_usage_in_bounds(self) -> None:
        """Invariante: total_used <= total_budget."""
        stats = self.mgr.get_stats()
        assert stats["total_used"] <= stats["total_budget"], (
            f"total_used={stats['total_used']} > total_budget={stats['total_budget']}"
        )


TestTokenBudgetMachine = TokenBudgetMachine.TestCase


class TestStructuredPromptProperties:
    """Propiedades del structured_prompt generator."""

    @given(
        instruction=_non_empty_text,
        max_tokens=_positive_int,
    )
    def test_structured_prompt_contains_instruction(
        self,
        instruction: str,
        max_tokens: int,
    ) -> None:
        """structured_prompt debe incluir la instruccion original.
        
        Propiedad: la funcion es un wrapper que preserva la instruccion
        del usuario sin alterarla.
        """
        prompt = structured_prompt(instruction, max_tokens=max_tokens)
        assert instruction in prompt

    @given(instruction=_non_empty_text)
    def test_structured_prompt_max_tokens_included(self, instruction: str) -> None:
        """El parametro max_tokens debe aparecer en el prompt generado."""
        prompt = structured_prompt(instruction, max_tokens=500)
        assert "500" in prompt

    @given(
        instruction=_non_empty_text,
        schema_key=st.text(min_size=1, max_size=20, alphabet=st.characters(
            whitelist_categories=("Lu", "Ll", "Nd"),
        )),
        schema_value=st.sampled_from(["string", "number", "boolean"]),
    )
    def test_structured_prompt_json_schema_included(
        self,
        instruction: str,
        schema_key: str,
        schema_value: str,
    ) -> None:
        """Con formato JSON_SCHEMA, el schema debe incluirse en el prompt."""
        schema: dict[str, Any] = {
            "type": "object",
            "properties": {schema_key: {"type": schema_value}},
        }
        prompt = structured_prompt(instruction, schema=schema)
        assert "```json" in prompt
        assert schema_key in prompt

    @given(
        instruction=_non_empty_text,
    )
    def test_structured_prompt_formats_are_distinct(self, instruction: str) -> None:
        """Los diferentes formatos deben producir prompts distinguibles.
        
        Propiedad: JSON_SCHEMA, MARKDOWN y FREE_TEXT deben tener
        estructuras de salida diferentes.
        """
        schema = {"type": "object", "properties": {"name": {"type": "string"}}}
        json_prompt = structured_prompt(instruction, schema=schema, format=OutputFormat.JSON_SCHEMA)
        md_prompt = structured_prompt(instruction, format=OutputFormat.MARKDOWN)
        free_prompt = structured_prompt(instruction, format=OutputFormat.FREE_TEXT)
        # JSON debe tener bloque de codigo
        assert "```json" in json_prompt
        # MARKDOWN debe mencionar secciones
        assert "## para secciones" in md_prompt
        # FREE_TEXT debe mencionar concisa
        assert "concisa" in free_prompt
        # Todos deben ser diferentes
        assert json_prompt != md_prompt
        assert md_prompt != free_prompt
        assert json_prompt != free_prompt

    @given(
        instruction=_non_empty_text,
        max_tokens=_positive_int,
    )
    def test_structured_prompt_always_returns_string(
        self,
        instruction: str,
        max_tokens: int,
    ) -> None:
        """structured_prompt siempre debe retornar un string no vacio.
        
        Propiedad: la funcion nunca falla para entradas validas.
        """
        prompt = structured_prompt(instruction, max_tokens=max_tokens)
        assert isinstance(prompt, str)
        assert len(prompt) > 0
