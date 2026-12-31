"""Tests del almacén de outcomes del canary y su CLI (spec canary-rollout §8).

Contrato:
  - `CanaryStore` persiste JSONL append-only y resume samples/failures/criticals;
  - recarga desde disco y valida variante/etapa;
  - CLI: `--record` escribe, `--status` evalúa el plan y `--report` resume;
  - exit codes 0/1/3/2.

Mutantes: contadores que ignoran críticos o fallos rompen los tests.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from harness.quality.canary_store import CanaryStore

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "scripts" / "canary.py"


def _load_cli():
    """Carga el CLI como módulo aislado.

    Returns:
        Módulo importado.
    """
    spec = importlib.util.spec_from_file_location("canary_cli_store_test", CLI)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_record_and_counts(tmp_path: Path) -> None:
    """El store resume muestras, fallos y críticos por etapa."""
    store = CanaryStore(tmp_path / "canary.jsonl")
    store.record("pstack", 5, True)
    store.record("pstack", 5, False)
    store.record("pstack", 5, False, critical=True)
    counts = store.counts("pstack", 5)
    assert (counts.samples, counts.failures, counts.criticals) == (3, 2, 1)
    assert store.counts("pstack", 20).samples == 0


def test_reload_and_variants(tmp_path: Path) -> None:
    """El JSONL se relee y las variantes salen ordenadas."""
    path = tmp_path / "canary.jsonl"
    store = CanaryStore(path)
    store.record("zeta", 5, True)
    store.record("alpha", 10, True)

    reloaded = CanaryStore(path)
    assert reloaded.variants() == ("alpha", "zeta")
    assert reloaded.counts("alpha", 10).samples == 1
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line]
    assert len(lines) == 2
    assert json.loads(lines[0])["variant"] == "zeta"


def test_all_counts_by_stage(tmp_path: Path) -> None:
    """`all_counts` agrupa por etapa."""
    store = CanaryStore(tmp_path / "canary.jsonl")
    store.record("v", 5, True)
    store.record("v", 20, False)
    data = store.all_counts("v")
    assert sorted(data) == [5, 20]
    assert data[20].failures == 1


@pytest.mark.parametrize(("variant", "stage"), [("", 5), ("v", 0), ("v", 101)])
def test_invalid_record_raises(tmp_path: Path, variant: str, stage: int) -> None:
    """Variante vacía o etapa fuera de rango → ValueError legible."""
    store = CanaryStore(tmp_path / "canary.jsonl")
    with pytest.raises(ValueError) as excinfo:
        store.record(variant, stage, True)
    assert "WHAT:" in str(excinfo.value)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _run(argv: list[str], monkeypatch: pytest.MonkeyPatch) -> int:
    """Ejecuta el CLI con argv dado.

    Args:
        argv: Argumentos sin el nombre del script.
        monkeypatch: Fixture de pytest.

    Returns:
        Exit code.
    """
    module = _load_cli()
    monkeypatch.setattr(sys, "argv", ["canary.py", *argv])
    return module.main()


def test_cli_record_then_status_promotes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`--record` escribe y `--status` promueve con 100 éxitos."""
    store = str(tmp_path / "canary.jsonl")
    for _ in range(100):
        assert (
            _run(
                ["--variant", "v", "--stage", "5", "--record", "success", "--store", store],
                monkeypatch,
            )
            == 0
        )
    assert (
        _run(
            [
                "--variant",
                "v",
                "--status",
                "--stages",
                "5",
                "--max-fail-rate",
                "0.05",
                "--store",
                store,
            ],
            monkeypatch,
        )
        == 0
    )


def test_cli_status_rolls_back_on_critical(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Un fallo crítico fuerza rollback aunque la tasa sea baja."""
    store = str(tmp_path / "canary.jsonl")
    for _ in range(100):
        _run(["--variant", "v", "--stage", "5", "--record", "success", "--store", store], monkeypatch)
    _run(["--variant", "v", "--stage", "5", "--record", "critical", "--store", store], monkeypatch)
    assert (
        _run(
            [
                "--variant",
                "v",
                "--status",
                "--stages",
                "5",
                "--max-fail-rate",
                "0.05",
                "--store",
                store,
            ],
            monkeypatch,
        )
        == 1
    )


def test_cli_status_holds_without_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Sin datos, el plan se queda en HOLD (exit 3)."""
    assert (
        _run(
            [
                "--variant",
                "v",
                "--status",
                "--stages",
                "5",
                "--max-fail-rate",
                "0.05",
                "--store",
                str(tmp_path / "canary.jsonl"),
            ],
            monkeypatch,
        )
        == 3
    )


def test_cli_report_and_invalid_record(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`--report` nunca falla; `--record` inválido devuelve 2."""
    store = str(tmp_path / "canary.jsonl")
    assert _run(["--report", "--store", store], monkeypatch) == 0
    assert _run(["--variant", "v", "--record", "quizas", "--store", store], monkeypatch) == 2
