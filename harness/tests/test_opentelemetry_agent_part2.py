"""
Tests para OpenTelemetry Agent — trazabilidad distribuida multi-agente.

Cubre: AgentTracer, trace_agent decorator, fallback graceful sin OTel instalado.
"""


from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from harness.observability.opentelemetry_agent import AgentTracer, trace_agent


class _SpanContextManager:
    """Context manager minimo que entrega un span mock."""

    def __init__(self, span: MagicMock) -> None:
        """Guarda el span que se devuelve al entrar."""
        self._span = span

    def __enter__(self) -> MagicMock:
        """Devuelve el span mock."""
        return self._span

    def __exit__(self, *args: object) -> None:
        """No suprime excepciones."""
        return


class TestGenAISemconv:
    """
    Semantic conventions GenAI estables 2026: span invoke_agent, atributos
    gen_ai.*, start_genai_span y extraccion de tokens de uso.
    """

    @staticmethod
    def _enable_otel_with_mock(
        monkeypatch: pytest.MonkeyPatch,
    ) -> tuple[MagicMock, MagicMock]:
        """
        Activa HAVE_OTEL en el modulo y parchea AgentTracer con un mock.

        Parchea ``trace_agent.__globals__`` (no una importacion por nombre)
        porque ``test_lazy_loading.py`` puede purgar ``sys.modules`` y recargar
        el paquete, dejando dos instancias del modulo: la vieja (usada por el
        closure de ``trace_agent``) y la nueva (importable por nombre). Parchear
        los globals del closure garantiza que el mock aplique en ambos casos.

        Args:
            monkeypatch: Fixture de pytest para restaurar el estado del modulo.

        Returns:
            Tupla (mock_tracer, span) para verificar atributos emitidos.
        """
        span = MagicMock()
        mock_tracer = MagicMock()
        mock_tracer._enabled = True
        mock_tracer.enabled = True
        mock_tracer._tracer = MagicMock()
        mock_tracer.start_genai_span.return_value = _SpanContextManager(span)
        module_globals = trace_agent.__globals__
        monkeypatch.setitem(module_globals, "AgentTracer", lambda *a, **kw: mock_tracer)
        monkeypatch.setitem(module_globals, "HAVE_OTEL", True)
        return mock_tracer, span

    # -- constantes de modulo ----------------------------------------------

    def test_module_genai_constants_defined(self) -> None:
        """Las constantes GenAI estables 2026 estan definidas en el modulo."""
        import harness.observability.opentelemetry_agent as otel_mod

        assert frozenset({"invoke_agent", "chat", "execute_tool"}) == otel_mod.GENAI_SPAN_NAMES
        assert otel_mod.GENAI_PROVIDER == "swarmind"
        assert otel_mod.ATTR_PROVIDER == "gen_ai.provider.name"
        assert otel_mod.ATTR_SYSTEM == "gen_ai.system"
        assert otel_mod.ATTR_MODEL == "gen_ai.request.model"
        assert otel_mod.ATTR_INPUT_TOKENS == "gen_ai.usage.input_tokens"
        assert otel_mod.ATTR_OUTPUT_TOKENS == "gen_ai.usage.output_tokens"

    def test_genai_span_names_is_immutable_set(self) -> None:
        """GENAI_SPAN_NAMES es un frozenset (inmutable)."""
        import harness.observability.opentelemetry_agent as otel_mod

        assert isinstance(otel_mod.GENAI_SPAN_NAMES, frozenset)
        with pytest.raises(AttributeError):
            otel_mod.GENAI_SPAN_NAMES.add("bogus")  # type: ignore[attr-defined]

    # -- start_genai_span ---------------------------------------------------

    def test_start_genai_span_without_otel_returns_none(self) -> None:
        """start_genai_span sin OTel retorna None (igual que start_span)."""
        tracer = AgentTracer()
        assert tracer.start_genai_span() is None

    def test_start_genai_span_defaults_to_invoke_agent(self) -> None:
        """start_genai_span usa operacion y atributos GenAI estandar por defecto."""
        tracer = object.__new__(AgentTracer)
        tracer._enabled = True
        tracer._tracer = MagicMock()

        tracer.start_genai_span()

        call = tracer._tracer.start_as_current_span.call_args
        assert call.args[0] == "invoke_agent"
        attrs = call.kwargs["attributes"]
        assert attrs["gen_ai.provider.name"] == "swarmind"
        assert attrs["gen_ai.system"] == "swarmind"
        assert attrs["gen_ai.request.model"] == "unknown"

    def test_start_genai_span_custom_operation_model_attributes(self) -> None:
        """start_genai_span acepta operacion estandar, modelo y atributos extra."""
        tracer = object.__new__(AgentTracer)
        tracer._enabled = True
        tracer._tracer = MagicMock()

        tracer.start_genai_span(
            operation="chat",
            model="gpt-4o",
            provider="swarmind",
            attributes={"agent.id": "chat-agent", "custom.key": 42},
        )

        call = tracer._tracer.start_as_current_span.call_args
        assert call.args[0] == "chat"
        attrs = call.kwargs["attributes"]
        assert attrs["gen_ai.request.model"] == "gpt-4o"
        assert attrs["agent.id"] == "chat-agent"
        assert attrs["custom.key"] == 42

    def test_start_genai_span_operations_are_standard(self) -> None:
        """Las operaciones soportadas son las de GENAI_SPAN_NAMES."""
        import harness.observability.opentelemetry_agent as otel_mod

        tracer = object.__new__(AgentTracer)
        tracer._enabled = True
        tracer._tracer = MagicMock()

        for operation in ("invoke_agent", "chat", "execute_tool"):
            assert operation in otel_mod.GENAI_SPAN_NAMES
            tracer.start_genai_span(operation=operation)
            assert tracer._tracer.start_as_current_span.call_args.args[0] == operation

    # -- trace_agent: atributos gen_ai.* y tokens ---------------------------

    def test_trace_agent_uses_invoke_agent_span_and_genai_attrs(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """trace_agent usa start_genai_span con invoke_agent y gen_ai.* + agent.*."""
        mock_tracer, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "implement")
        def build(model: str | None = None) -> str:
            """Simula una llamada GenAI."""
            return "ok"

        assert build(model="claude-3.5-sonnet") == "ok"

        call_kwargs = mock_tracer.start_genai_span.call_args.kwargs
        assert call_kwargs["operation"] == "invoke_agent"
        assert call_kwargs["provider"] == "swarmind"
        assert call_kwargs["model"] == "claude-3.5-sonnet"
        attrs = call_kwargs["attributes"]
        assert attrs["agent.id"] == "builder"
        assert attrs["agent.type"] == "builder"
        assert attrs["agent.delegation_depth"] == 1
        span.set_attribute.assert_any_call("agent.success", True)

    def test_trace_agent_model_defaults_to_unknown(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Sin kwargs.model, start_genai_span recibe None (fallback a unknown)."""
        mock_tracer, _ = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "implement")
        def build() -> str:
            """Simula una llamada GenAI sin modelo."""
            return "ok"

        assert build() == "ok"

        assert mock_tracer.start_genai_span.call_args.kwargs["model"] is None

    def test_trace_agent_emits_tokens_from_dict(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Si la funcion retorna dict con input/output_tokens, se emiten."""
        _, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "invoke")
        def build() -> dict[str, int]:
            """Simula una llamada GenAI con uso de tokens."""
            return {"input_tokens": 100, "output_tokens": 25}

        assert build() == {"input_tokens": 100, "output_tokens": 25}

        span.set_attribute.assert_any_call("gen_ai.usage.input_tokens", 100)
        span.set_attribute.assert_any_call("gen_ai.usage.output_tokens", 25)

    def test_trace_agent_emits_tokens_from_tokens_attribute(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Si la funcion retorna objeto con .tokens (dict), se emiten."""
        class LlmResult:
            """Resultado de LLM con atributo .tokens."""

            def __init__(self) -> None:
                self.tokens: dict[str, int] = {"input_tokens": 50, "output_tokens": 10}

        _, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("scientist", "invoke")
        def research() -> LlmResult:
            """Simula una investigacion con tokens."""
            return LlmResult()

        research()

        span.set_attribute.assert_any_call("gen_ai.usage.input_tokens", 50)
        span.set_attribute.assert_any_call("gen_ai.usage.output_tokens", 10)

    def test_trace_agent_emits_tokens_from_class_attributes(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Si la funcion retorna objeto con atributos de clase, se emiten."""
        class LlmResult:
            """Resultado de LLM con atributos de clase de tokens."""

            input_tokens = 30
            output_tokens = 7

        _, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "invoke")
        def build() -> LlmResult:
            """Simula una llamada GenAI con atributos de clase."""
            return LlmResult()

        build()

        span.set_attribute.assert_any_call("gen_ai.usage.input_tokens", 30)
        span.set_attribute.assert_any_call("gen_ai.usage.output_tokens", 7)

    def test_trace_agent_skips_token_attrs_without_usage(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Sin metricas de tokens, NO se emiten atributos gen_ai.usage.*."""
        _, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "invoke")
        def build() -> str:
            """Simula una llamada GenAI sin metricas de tokens."""
            return "plain result"

        assert build() == "plain result"

        emitted = {call.args[0]: call.args[1] for call in span.set_attribute.call_args_list}
        assert emitted.get("agent.success") is True
        assert "gen_ai.usage.input_tokens" not in emitted
        assert "gen_ai.usage.output_tokens" not in emitted

    def test_trace_agent_emits_partial_tokens_if_available(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Si solo hay input_tokens disponible, se emite solo ese atributo."""
        _, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "invoke")
        def build() -> dict[str, int]:
            """Simula una llamada con solo input_tokens."""
            return {"input_tokens": 100}

        assert build() == {"input_tokens": 100}

        emitted = {call.args[0]: call.args[1] for call in span.set_attribute.call_args_list}
        assert emitted.get("gen_ai.usage.input_tokens") == 100
        assert "gen_ai.usage.output_tokens" not in emitted

    def test_trace_agent_keeps_legacy_agent_attributes_on_success(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Se mantienen los atributos legacy agent.* en el span."""
        _, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "implement")
        def build() -> str:
            """Simula una llamada GenAI exitosa."""
            return "ok"

        assert build() == "ok"

        span.set_attribute.assert_any_call("agent.success", True)
        emitted = {call.args[0]: call.args[1] for call in span.set_attribute.call_args_list}
        assert emitted.get("agent.success") is True
        assert "agent.error" not in emitted

    def test_trace_agent_keeps_legacy_agent_attributes_on_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """En error, se emiten agent.success=False y agent.error."""
        _, span = self._enable_otel_with_mock(monkeypatch)

        @trace_agent("builder", "build")
        def failing_func() -> None:
            """Simula una llamada GenAI fallida."""
            raise RuntimeError("build failure")

        with pytest.raises(RuntimeError, match="build failure"):
            failing_func()

        span.set_attribute.assert_any_call("agent.success", False)
        span.set_attribute.assert_any_call("agent.error", "build failure")
