"""Tests SP-19: estado ``unknown`` del panel de salud (sin datos != fallo)."""

from __future__ import annotations

from unittest.mock import MagicMock

from harness.observability.harness_health import HarnessHealthReporter
from harness.tests.test_harness_health import (
    _HEALTHY_CONSISTENCY,
    _HEALTHY_LIFT,
    _healthy_drift,
    _healthy_telemetry,
)


class TestUnknownState:
    """Sin telemetria/drift los campos son None y los gates quedan unknown."""

    def test_sin_telemetria_token_unknown_no_degraded(self) -> None:
        """(AC-HLT1) telemetry=None -> token None, gate unknown, verdict unknown."""
        reporter = HarnessHealthReporter(
            drift=_healthy_drift(),
            consistency=dict(_HEALTHY_CONSISTENCY),
            lift_report=dict(_HEALTHY_LIFT),
        )
        health = reporter.collect()
        assert health.token_hit_rate is None
        assert health.token_gate_ok is None
        assert health.gate_status["token"] == "unknown"
        assert health.verdict == "unknown"
        assert "token" not in reporter.report()["failures"]

    def test_sin_drift_campos_none(self) -> None:
        """Sin drift los conteos son None (no 0 espurio)."""
        health = HarnessHealthReporter(telemetry=_healthy_telemetry()).collect()
        assert health.skills_total is None
        assert health.skills_retired is None
        assert health.skills_at_risk is None
        assert health.verdict == "healthy"

    def test_drift_con_ceros_reales_no_es_unknown(self) -> None:
        """Un drift con total=0 real es 0, no None (datos disponibles)."""
        drift = MagicMock()
        drift.report.return_value = {
            "total": 0,
            "retired": 0,
            "cap_exceeded": 0,
        }
        health = HarnessHealthReporter(
            telemetry=_healthy_telemetry(), drift=drift
        ).collect()
        assert health.skills_total == 0
        assert health.skills_retired == 0
        assert health.skills_at_risk == 0

    def test_unknown_con_fallo_real_sigue_degraded(self) -> None:
        """Sin telemetria pero consistencia baja (dato real) -> degraded."""
        reporter = HarnessHealthReporter(
            drift=_healthy_drift(),
            consistency={"consistency_score": 0.2},
            lift_report=dict(_HEALTHY_LIFT),
        )
        health = reporter.collect()
        assert health.gate_status["token"] == "unknown"
        assert health.gate_status["consistency"] == "fail"
        assert health.verdict == "degraded"
        assert reporter.report()["failures"] == ["consistency"]

    def test_json_y_markdown_muestran_unknown(self) -> None:
        """(AC-HLT3) report/to_json y Markdown exponen unknown explicito."""
        reporter = HarnessHealthReporter()
        payload = reporter.report()
        assert payload["token_hit_rate"] is None
        assert payload["token_gate_ok"] is None
        assert payload["skills_total"] is None
        assert payload["verdict"] == "unknown"
        assert payload["gate_status"]["token"] == "unknown"
        markdown = reporter.summary_markdown()
        assert "token_status | unknown" in markdown
        assert "harmful_status | unknown" in markdown
        assert "consistency_status | unknown" in markdown
        assert "token_hit_rate | unknown" in markdown
        assert "skills_total | unknown" in markdown
        assert "verdict: unknown" in markdown
