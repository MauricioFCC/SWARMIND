"""Contract tests de fachadas refactorizadas con Strangler (SP-18, lote 1).

WHAT: congela la API publica de ``QAOrchestrator.execute``,
``OptimizationPipeline.optimize`` y ``run_pbt_stage`` tras extraer sus
responsabilidades a helpers <= 30 lineas. WHY: AC-DEC1 exige que la fachada
no cambie aunque la implementacion se divida. WHERE: lo consumen los tests de
regresion de ``harness/qa``, ``harness/memory_rag`` y ``harness/validation``.
"""

from __future__ import annotations

import inspect

import pytest

from harness.memory_rag.optimization_pipeline.core import OptimizationPipeline
from harness.memory_rag.optimization_pipeline.models import OptimizationResult
from harness.orchestrator.worktable.core import Worktable
from harness.orchestrator.worktable.models import Compendium
from harness.qa.detector import AnomalyReport, VisualAnomalyDetector
from harness.qa.orchestrator import (
    OrchestrationReport,
    PipelineStatus,
    QAOrchestrator,
)
from harness.validation import pbt_stage, pbt_templates
from harness.validation.pbt_stage import (
    _infer_pbt_hypotheses,
    _strategy_for_annotation,
    run_pbt_stage,
)

_GOOD_SOURCE = (
    "def add(a: int, b: int) -> int:\n"
    "    '''Suma dos enteros y devuelve el resultado.'''\n"
    "    return a + b\n"
)


class TestFachadaQAOrchestrator:
    """Contrato publico de ``QAOrchestrator.execute``."""

    def test_firma_publica_intacta(self) -> None:
        """Los parametros y defaults de execute no cambian."""
        params = inspect.signature(QAOrchestrator.execute).parameters
        assert list(params) == [
            "self", "componente", "test_files", "especificacion",
            "resultados_previos", "config",
        ]
        assert params["test_files"].default is None
        assert params["config"].default is None

    def test_execute_devuelve_reporte_con_4_capas(self) -> None:
        """La fachada devuelve OrchestrationReport con L1..L4."""
        report = QAOrchestrator().execute(
            componente="auth-service",
            test_files=["tests/test_auth.py"],
            especificacion="Autenticacion JWT",
        )
        assert isinstance(report, OrchestrationReport)
        assert len(report.layers) == 4
        assert report.estado in PipelineStatus
        assert 0.0 <= report.calidad_global <= 1.0

    def test_componente_vacio_lanza_value_error(self) -> None:
        """El contrato de validacion se conserva."""
        with pytest.raises(ValueError, match="componente"):
            QAOrchestrator().execute(componente="   ")

    def test_sin_datos_calidad_neutral(self) -> None:
        """_calcular_calidad_global sin datos ni capas devuelve 0.5."""
        orchestrator = QAOrchestrator()
        assert orchestrator._calcular_calidad_global(
            None, None, None, None, []
        ) == pytest.approx(0.5)


class TestFachadaOptimizationPipeline:
    """Contrato publico de ``OptimizationPipeline.optimize``."""

    def test_firma_keyword_only_intacta(self) -> None:
        """Los parametros keyword-only y defaults de optimize no cambian."""
        params = inspect.signature(OptimizationPipeline.optimize).parameters
        assert list(params)[:3] == ["self", "agent_id", "session_id"]
        assert params["agent_id"].default == "default"
        assert params["force_no_cache"].default is False

    def _pipeline_minimal(self) -> OptimizationPipeline:
        """Pipeline sin subsistemas opcionales para aislar la fachada."""
        return OptimizationPipeline(
            enable_cache=False,
            enable_budget=False,
            enable_lazy_skills=False,
            enable_context_window=False,
            enable_prompt_cache=False,
            enable_trajectory_compression=False,
            enable_multi_pass_compaction=False,
        )

    def test_optimize_devuelve_resultado_con_campos(self) -> None:
        """optimize devuelve OptimizationResult con metricas de tokens."""
        result = self._pipeline_minimal().optimize(
            agent_id="coder", user_message="analiza esto"
        )
        assert isinstance(result, OptimizationResult)
        assert isinstance(result.optimized_prompt, str)
        assert result.tokens_before >= 0
        assert result.tokens_after >= 0

    def test_get_stats_conserva_claves(self) -> None:
        """get_stats mantiene las claves historicas y agrega derivadas."""
        stats = self._pipeline_minimal().get_stats()
        assert stats["optimizations"] == 0
        assert "avg_duration_ms" in stats
        assert "cache_hit_rate" in stats


class TestFachadaPbtStage:
    """Contrato publico de ``run_pbt_stage`` y plantillas PBT."""

    def test_firma_run_pbt_stage_intacta(self) -> None:
        """Los parametros y defaults de run_pbt_stage no cambian."""
        params = inspect.signature(run_pbt_stage).parameters
        assert list(params) == [
            "func_source", "agent_name", "max_examples", "timeout_per_example",
        ]
        assert params["max_examples"].default == 50
        assert params["timeout_per_example"].default == pytest.approx(30.0)

    def test_fuente_vacia_lanza_value_error(self) -> None:
        """run_pbt_stage valida la entrada igual que antes."""
        with pytest.raises(ValueError, match="func_source"):
            run_pbt_stage("   ", "agent")

    def test_plantillas_y_fachada_coinciden(self) -> None:
        """La fachada pbt_stage y pbt_templates producen las mismas plantillas."""
        invariants = ["devuelve", "suma"]
        assert _infer_pbt_hypotheses(_GOOD_SOURCE, invariants, 10) == (
            pbt_templates.infer_pbt_hypotheses(_GOOD_SOURCE, invariants, 10)
        )
        assert _strategy_for_annotation(None) == "st.integers(min_value=-100, max_value=100)"

    def test_codigo_invalido_devuelve_vacio(self) -> None:
        """Codigo que no parsea no genera hypotheses."""
        assert _infer_pbt_hypotheses("def broken(:", ["devuelve"], 10) == []
        assert pbt_stage._extract_docstring_invariants("def broken(:") == []


class TestFachadaDetector:
    """Contrato publico de ``VisualAnomalyDetector.scan`` (lote 2)."""

    def test_firma_publica_intacta(self) -> None:
        """scan conserva parametros y defaults."""
        params = inspect.signature(VisualAnomalyDetector.scan).parameters
        assert list(params) == ["self", "resultados", "linea_base"]
        assert params["linea_base"].default is None

    def test_scan_devuelve_reporte(self) -> None:
        """scan valida y devuelve AnomalyReport con total_checks."""
        report = VisualAnomalyDetector().scan({"check_a": 0.95, "check_b": 0.4})
        assert isinstance(report, AnomalyReport)
        assert report.total_checks == 2
        assert 0.0 <= report.anomaly_rate <= 1.0

    def test_resultados_invalidos_lanzan_errores(self) -> None:
        """El contrato de tipos y no vacio se conserva."""
        with pytest.raises(TypeError):
            VisualAnomalyDetector().scan([])  # type: ignore[arg-type]
        with pytest.raises(ValueError):
            VisualAnomalyDetector().scan({})


class TestFachadaWorktable:
    """Contrato publico de ``Worktable.debate`` (lote 2)."""

    def test_firma_publica_intacta(self) -> None:
        """debate conserva parametros y defaults."""
        params = inspect.signature(Worktable.debate).parameters
        assert list(params) == [
            "self", "topic", "agents", "rounds", "use_bundler", "creative_mode",
        ]
        assert params["rounds"].default == 3
        assert params["creative_mode"].default is False

    def test_debate_una_ronda_devuelve_compendio(self) -> None:
        """debate con rounds=1 devuelve Compendium con participantes."""
        result = Worktable().debate("Tema de prueba", rounds=1)
        assert isinstance(result, Compendium)
        assert result.rounds == 1
        assert result.participants
