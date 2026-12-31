"""Tests de ablación de componentes y swarmind-lite (spec harness-evidence-suite, SP-05)."""

from __future__ import annotations

import pytest

from harness.evals.ablation import (
    COMPONENTS,
    FULL_PROFILE,
    LITE_PROFILE,
    AblationReport,
    HarnessProfile,
    ablation_matrix,
    drop_component,
    marginal_loss_pp,
    run_ablation,
)


def test_profiles_full_and_lite() -> None:
    """El perfil full activa todo; lite no activa ningún componente."""
    assert set(FULL_PROFILE.enabled()) == set(COMPONENTS)
    assert LITE_PROFILE.name == "swarmind-lite"
    assert LITE_PROFILE.enabled() == ()
    assert LITE_PROFILE.ablated is None


def test_drop_component_and_matrix() -> None:
    """Apagar un componente lo marca ablated y la matriz cubre los cinco."""
    dropped = drop_component(FULL_PROFILE, "memory")
    assert dropped.ablated == "memory"
    assert not dropped.memory
    assert "memory" not in dropped.enabled()
    with pytest.raises(ValueError):
        drop_component(FULL_PROFILE, "desconocido")
    matrix = ablation_matrix()
    assert len(matrix) == len(COMPONENTS)
    assert {profile.ablated for profile in matrix} == set(COMPONENTS)


def test_run_ablation_detects_memory_value() -> None:
    """Un ejecutor sensible a memoria muestra caída al apagarla."""

    def executor(task_id: str, profile: HarnessProfile, trial: int) -> bool:
        return profile.memory

    profiles = (FULL_PROFILE, *ablation_matrix())
    tasks = [f"t{i}" for i in range(4)]
    report = run_ablation(profiles, tasks, executor, trials=2)
    by_component = {item.dropped_component: item for item in report.results}
    assert by_component[None].pass_rate == pytest.approx(1.0)
    assert by_component["memory"].delta_pp == pytest.approx(-100.0)
    assert marginal_loss_pp(report, "memory") == pytest.approx(100.0)
    assert by_component["verification"].delta_pp == pytest.approx(0.0)


def test_ranking_and_lite_baseline() -> None:
    """Ranking ordena por pass rate y lite puede ser línea base."""

    def executor(task_id: str, profile: HarnessProfile, trial: int) -> bool:
        return profile.skills

    report = run_ablation([FULL_PROFILE, LITE_PROFILE], ["t1", "t2"], executor)
    assert report.baseline_profile == "full"
    assert report.ranking()[0].pass_rate >= report.ranking()[-1].pass_rate
    assert report.ranking()[-1].profile == "swarmind-lite"
    lite_only = run_ablation([LITE_PROFILE], ["t1"], executor)
    assert lite_only.results[0].delta_pp == pytest.approx(0.0)


def test_invalid_ablation_inputs() -> None:
    """Valida perfiles, tareas, trials y nombres únicos."""

    def executor(task_id: str, profile: HarnessProfile, trial: int) -> bool:
        return True

    with pytest.raises(ValueError):
        run_ablation([], ["t"], executor)
    with pytest.raises(ValueError):
        run_ablation([FULL_PROFILE], [], executor)
    with pytest.raises(ValueError):
        run_ablation([FULL_PROFILE], ["t"], executor, trials=0)
    with pytest.raises(ValueError):
        run_ablation([FULL_PROFILE, FULL_PROFILE], ["t"], executor)
    empty = AblationReport("full", ())
    with pytest.raises(KeyError):
        marginal_loss_pp(empty, "memory")


__all__ = []
