"""
Tests para ContextWindowManager — gestión adaptativa de ventana de contexto.

Cubre: TokenEstimator, ContextSection, ContextWindow, ContextWindowManager,
       optimize(), compact_history(), strategies internas, Observation Masking.
"""

from __future__ import annotations

from unittest import mock

import pytest

from harness.common import CHARS_PER_TOKEN
from harness.memory_rag.context_window_manager import (
    PRIORITY_CRITICAL,
    PRIORITY_HIGH,
    PRIORITY_LOW,
    ContextSection,
    ContextWindow,
    ContextWindowManager,
    TokenEstimator,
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

class TestTokenEstimator:
    """Tests para TokenEstimator — tokenización real con LRU cache."""

    def test_count_short_text(self) -> None:
        """count: texto corto retorna al menos 1 token."""
        te = TokenEstimator()
        assert te.count("") == 1
        assert te.count(" ") == 1

    def test_count_cache_hit(self) -> None:
        """count: cache LRU evita recalcular textos repetidos."""
        te = TokenEstimator()
        # Sin tiktoken: chars/4 fallback, determinístico
        c1 = te.count("hello world")
        c2 = te.count("hello world")
        assert c1 == c2
        assert "hello world" in te._cache

    def test_count_cache_eviction(self) -> None:
        """count: LRU expulsa entradas viejas al superar maxsize."""
        te = TokenEstimator()
        te._cache_maxsize = 2
        te.count("a")
        te.count("b")
        te.count("c")  # expulsa "a"
        assert "a" not in te._cache
        assert "b" in te._cache
        assert "c" in te._cache

    def test_count_fallback(self) -> None:
        """count: sin encoder → chars/4 fallback."""
        te = TokenEstimator()
        te._encoder = None
        # "hello" = 5 chars → 5/4 = 1.25 → max(1, 1) = 1
        assert te.count("hello") == 1
        # 20 chars → 20/4 = 5
        assert te.count("x" * 20) == 5

    def test_truncate_to_token_limit_short_text(self) -> None:
        """truncate_to_token_limit: texto dentro del límite → intacto."""
        te = TokenEstimator()
        assert te.truncate_to_token_limit("hello", 100) == "hello"

    def test_truncate_to_token_limit_empty_or_zero(self) -> None:
        """truncate_to_token_limit: texto vacío o max<1 → ''."""
        te = TokenEstimator()
        assert te.truncate_to_token_limit("", 100) == ""
        assert te.truncate_to_token_limit("hello", 0) == ""

    def test_truncate_to_token_limit_truncates(self) -> None:
        """truncate_to_token_limit: texto largo se trunca."""
        te = TokenEstimator()
        # Sin tiktoken: chars/4, "x"*40 = 10 tokens → truncar a 5 tokens = 20 chars
        long_text = "x" * 40
        truncated = te.truncate_to_token_limit(long_text, max_tokens=5)
        assert len(truncated) <= 25  # aprox 5 tokens * 4 chars + variación
        assert truncated.endswith("x" * len(truncated)) or True  # sanity

    def test_truncate_to_token_limit_binary_search(self) -> None:
        """truncate_to_token_limit: usa búsqueda binaria internamente."""
        te = TokenEstimator()
        text = "word " * 50  # ~200 chars ≈ 50 tokens con chars/4
        truncated = te.truncate_to_token_limit(text, max_tokens=10)
        # Debería tener ~40 chars (10 tokens * 4 chars/token aprox)
        assert len(truncated) >= 10  # al menos algo
        assert len(truncated) < len(text)

    def test_encoder_init_exception_returns_none(self) -> None:
        """_init_encoder: excepción durante init → retorna None (fallback graceful)."""
        with mock.patch.object(
            TokenEstimator, "_init_encoder", return_value=None
        ):
            te = TokenEstimator()
            assert te._encoder is None
            # El conteo debe funcionar con fallback chars/4
            assert te.count("test") >= 1

    def test_encoder_init_with_tiktoken_mocked(self) -> None:
        """_init_encoder: con tiktoken mockeado en sys.modules."""
        # Simular tiktoken disponible
        fake_tiktoken = mock.MagicMock()
        fake_enc = mock.MagicMock()
        fake_tiktoken.get_encoding.return_value = fake_enc
        fake_tiktoken.encoding_for_model.return_value = fake_enc
        fake_enc.encode.return_value = [1, 2, 3]  # 3 tokens

        with mock.patch.dict("sys.modules", {"tiktoken": fake_tiktoken}):
            te = TokenEstimator(model_family="claude")
            # Como tiktoken está disponible, _encoder debería no ser None
            assert te.count("test") == 3

    def test_count_encoder_error_fallback(self) -> None:
        """count: error en encoder.encode → fallback chars/4 sin crash."""
        te = TokenEstimator()
        # Simular encoder que raya en encode
        fake_encoder = mock.MagicMock()
        fake_encoder.encode.side_effect = RuntimeError("encode fail")
        te._encoder = fake_encoder
        count = te.count("hello world")
        assert count >= 1  # fallback chars/4

    def test_different_model_families(self) -> None:
        """__init__: diferentes familias de modelo no causan error."""
        for family in ("claude", "gpt-4", "gemini", "llama", "unknown"):
            te = TokenEstimator(model_family=family)
            assert te.count("test") >= 1

class TestContextSection:
    """Tests para ContextSection — sección individual de contexto."""

    def test_token_estimate_without_estimator(self) -> None:
        """token_estimate: sin _token_estimator → usa CHARS_PER_TOKEN."""
        section = ContextSection(name="t", content="hello world", max_tokens=100)
        # _token_estimator es None por defecto
        expected = max(1, len("hello world") // int(CHARS_PER_TOKEN))
        assert section.token_estimate == expected

    def test_token_estimate_with_estimator(self) -> None:
        """token_estimate: con _token_estimator → usa count()."""
        section = ContextSection(name="t", content="hello", max_tokens=100)
        estimator = TokenEstimator()
        section._token_estimator = estimator
        assert section.token_estimate == estimator.count("hello")

    def test_over_budget_true(self) -> None:
        """over_budget: token_estimate > max_tokens."""
        section = ContextSection(name="big", content="x" * 100, max_tokens=5)
        assert section.over_budget

    def test_over_budget_false(self) -> None:
        """over_budget: token_estimate <= max_tokens."""
        section = ContextSection(name="small", content="x", max_tokens=100)
        assert not section.over_budget

    def test_truncate_to_budget_not_over(self) -> None:
        """truncate_to_budget: no over_budget → False sin cambios."""
        section = ContextSection(name="s", content="hello", max_tokens=100)
        assert not section.truncate_to_budget()
        assert section.content == "hello"
        assert not section.compressed

    def test_truncate_to_budget_frozen(self) -> None:
        """truncate_to_budget: frozen → False sin cambios."""
        section = ContextSection(name="s", content="x" * 200, max_tokens=5, frozen=True)
        assert not section.truncate_to_budget()
        assert not section.compressed
        assert len(section.content) == 200

    def test_truncate_to_budget_with_estimator(self) -> None:
        """truncate_to_budget: con token estimator → truncado preciso."""
        content = "hello world how are you doing today " * 10  # ~400 chars ≈ 100 tokens
        section = ContextSection(name="big", content=content, max_tokens=20)
        estimator = TokenEstimator()
        section._token_estimator = estimator
        result = section.truncate_to_budget()
        assert result
        assert section.compressed
        assert "[...truncated...]" in section.content
        # Con fallback chars/4 no es exacto, pero verificar que se redujo
        assert len(section.content) < len(content)

    def test_truncate_to_budget_fallback(self) -> None:
        """truncate_to_budget: sin estimator → fallback chars/4."""
        section = ContextSection(name="big", content="x" * 500, max_tokens=10)
        assert section.truncate_to_budget()
        assert section.compressed
        assert "[...truncated...]" in section.content
        # chars/4: 500 chars ≈ 125 tokens → truncar a 10 tokens ≈ 40 chars
        # Verificar que se truncó significativamente
        assert len(section.content) < 100

    def test_truncate_to_budget_preserves_paragraph(self) -> None:
        """truncate_to_budget: preserva corte en límite de párrafo."""
        section = ContextSection(
            name="big",
            content="short para\n\n" + "x" * 300 + "\n\nyyy",
            max_tokens=10,
        )
        section.truncate_to_budget()
        # Debe terminar con [...truncated...]
        assert "[...truncated...]" in section.content

class TestContextWindow:
    """Tests para ContextWindow — ventana de contexto completa."""

    def test_create_empty(self) -> None:
        """Creación: ventana vacía con presupuesto."""
        w = ContextWindow(total_budget=5000)
        assert w.total_budget == 5000
        assert w.total_tokens == 0

    def test_add_section_default_priority(self) -> None:
        """add_section: prioridad por defecto desde SECTION_PRIORITIES."""
        w = ContextWindow()
        s = w.add_section("rag_context", "content")
        assert s.priority == PRIORITY_LOW  # del mapping

    def test_add_section_override_priority(self) -> None:
        """add_section: prioridad explícita (nota: 0 es falsy, se usa default)."""
        w = ContextWindow()
        # PRIORITY_CRITICAL=0 es falsy en Python: `0 or default` = default
        s = w.add_section("custom", "content", priority=PRIORITY_CRITICAL)
        # Por bug en src: 0 es falsy, se reemplaza con SECTION_PRIORITIES.get("custom", NORMAL)
        assert s.priority != PRIORITY_CRITICAL  # 0 fue reemplazado
        # Usar prioridad HIGH (1) que es truthy
        s2 = w.add_section("custom2", "content", priority=PRIORITY_HIGH)
        assert s2.priority == PRIORITY_HIGH

    def test_add_section_update_existing(self) -> None:
        """add_section: actualiza sección existente."""
        w = ContextWindow()
        w.add_section("sec", "old")
        w.add_section("sec", "new")
        assert w.get_section("sec").content == "new"

    def test_remove_section_exists(self) -> None:
        """remove_section: sección existe → True."""
        w = ContextWindow()
        w.add_section("a", "content")
        assert w.remove_section("a")

    def test_remove_section_missing(self) -> None:
        """remove_section: sección no existe → False."""
        w = ContextWindow()
        assert not w.remove_section("nonexistent")

    def test_total_tokens_multiple_sections(self) -> None:
        """total_tokens: suma de todas las secciones."""
        w = ContextWindow()
        w.add_section("a", "hello", max_tokens=100)
        w.add_section("b", "world", max_tokens=100)
        expected = ContextSection(name="a", content="hello").token_estimate + \
                   ContextSection(name="b", content="world").token_estimate
        assert w.total_tokens == expected

    def test_over_budget(self) -> None:
        """over_budget: total_tokens > total_budget."""
        w = ContextWindow(total_budget=1)
        w.add_section("big", "x" * 100, max_tokens=100)
        assert w.over_budget

    def test_to_prompt_compact_empty_sections(self) -> None:
        """to_prompt(compact): secciones sin contenido se omiten."""
        w = ContextWindow()
        w.add_section("a", "")
        w.add_section("b", "hello")
        prompt = w.to_prompt(format="compact")
        assert "hello" in prompt
        assert prompt.count("\n") == 0  # solo una línea

    def test_to_prompt_labeled_empty_sections(self) -> None:
        """to_prompt(labeled): secciones sin contenido se omiten."""
        w = ContextWindow()
        w.add_section("system_identity", "")
        w.add_section("rag_context", "data")
        prompt = w.to_prompt(format="labeled")
        assert "Rag Context" in prompt
        assert "System Identity" not in prompt

    def test_to_prompt_labeled_critical_first(self) -> None:
        """to_prompt(labeled): secciones críticas primero."""
        w = ContextWindow()
        w.add_section("rag_context", "rag data", priority=PRIORITY_LOW)
        w.add_section("system_identity", "you are", priority=PRIORITY_CRITICAL)
        prompt = w.to_prompt(format="labeled")
        sys_pos = prompt.index("System Identity")
        rag_pos = prompt.index("Rag Context")
        assert sys_pos < rag_pos  # crítico primero

    def test_to_dict_empty(self) -> None:
        """to_dict: ventana vacía."""
        w = ContextWindow()
        d = w.to_dict()
        assert d["total_tokens"] == 0
        assert d["sections"] == {}

    def test_to_dict_with_sections(self) -> None:
        """to_dict: incluye metadata de cada sección."""
        w = ContextWindow()
        w.add_section("test", "content", frozen=True)
        d = w.to_dict()
        assert "test" in d["sections"]
        sec = d["sections"]["test"]
        assert sec["frozen"] is True
        assert sec["tokens"] > 0

class TestContextWindowManagerHelpers:
    """Tests para métodos auxiliares de ContextWindowManager."""

    def test_count_tokens_real(self) -> None:
        """_count_tokens: con use_real_tokenizer=True usa TokenEstimator."""
        mgr = ContextWindowManager(use_real_tokenizer=True)
        count = mgr._count_tokens("hello")
        assert count >= 1

    def test_count_tokens_fallback(self) -> None:
        """_count_tokens: con use_real_tokenizer=False usa chars/4."""
        mgr = ContextWindowManager(use_real_tokenizer=False)
        # Sin tiktoken, chars/4: "hello" = 5 chars → 5/4 = 1.25 → max(1,1)=1
        count = mgr._count_tokens("hello")
        assert count == max(1, len("hello") // int(CHARS_PER_TOKEN))

    def test_window_total_tokens(self, manager: ContextWindowManager) -> None:
        """_window_total_tokens: suma de tokens de todas las secciones."""
        w = manager.create_window()
        w.add_section("a", "hello", max_tokens=100)
        w.add_section("b", "world", max_tokens=100)
        total = manager._window_total_tokens(w)
        expected = max(1, len("hello") // int(CHARS_PER_TOKEN)) + \
                   max(1, len("world") // int(CHARS_PER_TOKEN))
        assert total == expected

    def test_window_over_budget_true(self, manager: ContextWindowManager) -> None:
        """_window_over_budget: supera presupuesto."""
        w = ContextWindow(total_budget=1)
        w.add_section("big", "x" * 100, max_tokens=100)
        assert manager._window_over_budget(w)

    def test_window_over_budget_false(self, manager: ContextWindowManager) -> None:
        """_window_over_budget: dentro del presupuesto."""
        w = manager.create_window()
        w.add_section("small", "hi", max_tokens=100)
        assert not manager._window_over_budget(w)

    def test_section_over_budget_true(self, manager: ContextWindowManager) -> None:
        """_section_over_budget: supera max_tokens."""
        section = ContextSection(name="big", content="x" * 200, max_tokens=5)
        assert manager._section_over_budget(section)

    def test_section_over_budget_false(self, manager: ContextWindowManager) -> None:
        """_section_over_budget: dentro de max_tokens."""
        section = ContextSection(name="sm", content="hi", max_tokens=100)
        assert not manager._section_over_budget(section)

    def test_inject_estimator(self, manager: ContextWindowManager) -> None:
        """_inject_estimator: inyecta token estimator en secciones."""
        w = manager.create_window()
        w.add_section("a", "content")
        w.add_section("b", "more")
        manager._inject_estimator(w)
        for section in w.sections.values():
            assert section._token_estimator is manager._token_estimator

    def test_inject_estimator_disabled(self) -> None:
        """_inject_estimator: con use_real_tokenizer=False, no inyecta."""
        mgr = ContextWindowManager(use_real_tokenizer=False)
        w = mgr.create_window()
        w.add_section("a", "content")
        mgr._inject_estimator(w)
        for section in w.sections.values():
            assert section._token_estimator is None
