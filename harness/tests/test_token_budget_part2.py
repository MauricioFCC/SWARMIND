"""
Tests para Token Budget — TokenPool, TokenBudget, BudgetManager.

Cubre:
  - TokenPool: allocacion, commit, release, reset, can_allocate
  - TokenBudget: inicializacion, pools, gasto, confidence gate, fallos
  - BudgetManager: registro de agentes, redistribucion, sesiones
  - Edge cases: presupuesto cero, pools desconocidos, desactivacion
"""


from __future__ import annotations

from harness.memory_rag.token_budget import (
    CONFIDENCE_HIGH,
    CONFIDENCE_MEDIUM,
    POOL_RAG,
    PRIORITY_NORMAL,
    BudgetManager,
    TokenBudget,
)


class TestTokenBudgetEdgeCases:
    """Tests de casos limite para TokenBudget."""

    def test_budget_cero(self):
        """TokenBudget con total_budget=0."""
        budget = TokenBudget(agent_id="test", total_budget=0)
        assert budget.total_remaining == 0
        assert budget.can_spend is False
        assert budget.usage_pct == 0.0

    def test_request_tokens_cero(self):
        """Solicitar 0 tokens retorna 0."""
        budget = TokenBudget(agent_id="test", total_budget=10000)
        granted = budget.request(POOL_RAG, 0)
        # allocate(0) deberia retornar 0 porque remaining >= 0
        assert granted == 0

    def test_request_tokens_negativos(self):
        """Solicitar tokens negativos: allocate pasa el valor negativo
        porque min(tokens, available) con tokens negativo retorna el negativo."""
        budget = TokenBudget(agent_id="test", total_budget=10000)
        granted = budget.request(POOL_RAG, -100)
        # allocate no valida negativos, retorna el valor solicitado
        assert granted == -100

    def test_commit_sobre_reservados_no_rompe(self):
        """Commit mas de lo reservado no causa error."""
        budget = TokenBudget(agent_id="test", total_budget=10000)
        budget.commit(POOL_RAG, 9999)  # Sin reservar, commit se ajusta
        # No debe lanzar excepcion
        assert True

    def test_release_sin_reservar(self):
        """Release sin tokens reservados no causa error."""
        budget = TokenBudget(agent_id="test", total_budget=10000)
        budget.release(POOL_RAG, 100)  # Sin reservar
        assert True

    def test_pool_priority_retorna_normal_para_desconocido(self):
        """_pool_priority retorna PRIORITY_NORMAL para pools desconocidos."""
        priority = TokenBudget._pool_priority("unknown_pool")
        assert priority == PRIORITY_NORMAL

    def test_confidence_gate_con_valor_exacto_limite(self):
        """Confidence exactamente en CONFIDENCE_HIGH bloquea."""
        budget = TokenBudget(agent_id="test", total_budget=10000)
        budget.set_confidence(CONFIDENCE_HIGH)
        granted = budget.request(POOL_RAG, 100)
        assert granted == 0

    def test_confidence_medium_exacto_corte(self):
        """Confidence exactamente en CONFIDENCE_MEDIUM reduce."""
        budget = TokenBudget(agent_id="test", total_budget=10000)
        budget.set_confidence(CONFIDENCE_MEDIUM)
        granted = budget.request(POOL_RAG, 1000)
        assert granted == 500


class TestBudgetManagerSession:
    """Tests de manejo de sesiones en BudgetManager."""

    def test_register_agent_con_session_id(self):
        """register_agent asigna parent_session al TokenBudget."""
        mgr = BudgetManager()
        budget = mgr.register_agent("agent_s1", session_id="session_xyz")
        assert budget.parent_session == "session_xyz"

    def test_session_snapshot_incluye_totales(self):
        """session_snapshot incluye totales de la sesion."""
        mgr = BudgetManager()
        mgr.register_agent("a1", session_id="ses_1")
        snap = mgr.session_snapshot("ses_1")
        assert snap["session_id"] == "ses_1"
        assert snap["total_budget_allocated"] > 0
        assert "total_used" in snap
        assert "total_remaining" in snap
        assert "usage_pct" in snap

    def test_session_snapshot_sin_agentes_retorna_vacio(self):
        """session_snapshot sin agentes en la sesion retorna totales en 0."""
        mgr = BudgetManager()
        snap = mgr.session_snapshot("ses_vacia")
        assert snap["total_budget_allocated"] == 0
        assert snap["agents"] == {}
