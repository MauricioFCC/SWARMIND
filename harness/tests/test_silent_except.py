"""Tests del escáner y ratchet de excepciones silenciosas (SP-13).

Contratos: detección AST de los 4 tipos de escape, no falsos positivos con
diagnóstico/raise/return con valor, ratchet decrease-only, CLI con baseline
temporal y PBT de conteo.
"""

from __future__ import annotations

import json
import sys
from itertools import starmap
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

ROOT = Path(__file__).resolve().parent.parent.parent
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import check_silent_except

from harness.quality.silent_except import (
    SilentExceptFinding,
    count_by_kind,
    evaluate,
    scan_paths,
    scan_source,
)

_KIND_BY_STMT = {
    "pass": "pass",
    "continue": "continue",
    "break": "break",
    "return None": "return_none",
}

_SOURCE_CUATRO_TIPOS = '''
def a():
    try:
        f()
    except Exception:
        pass

def b():
    for _ in range(1):
        try:
            f()
        except Exception:
            continue

def c():
    while True:
        try:
            f()
        except Exception:
            break

def d():
    try:
        f()
    except Exception:
        return None
'''

_SOURCE_NO_SILENCIOSOS = '''
import logging
logger = logging.getLogger(__name__)

def a():
    try:
        f()
    except Exception:
        logger.exception("boom")

def b():
    try:
        f()
    except Exception:
        raise

def c():
    try:
        f()
    except Exception:
        return 1

def d():
    try:
        f()
    except Exception:
        pass
        logger.warning("x")

def e():
    try:
        f()
    except Exception:
        ...
'''

_SILENCIOSO_PASS = "try:\n    f()\nexcept Exception:\n    pass\n"


def test_detecta_los_cuatro_tipos() -> None:
    """Detecta pass, continue, break y return None en handlers separados."""
    findings = scan_source(_SOURCE_CUATRO_TIPOS, "demo.py")
    assert [f.kind for f in findings] == [
        "pass", "continue", "break", "return_none"
    ]
    assert all(f.path == "demo.py" and f.line > 0 for f in findings)


def test_ignora_handlers_con_diagnostico_o_valor() -> None:
    """Handlers que loguean, relanzan, devuelven valor o mezclan no cuentan."""
    assert scan_source(_SOURCE_NO_SILENCIOSOS) == []


def test_sintaxis_invalida_devuelve_vacio_y_avisa(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Un archivo que no parsea no rompe el escáner y deja warning."""
    with caplog.at_level("WARNING"):
        assert scan_source("def roto(:\n", "roto.py") == []
    assert any("roto.py" in record.message for record in caplog.records)


def test_evaluate_solo_falla_si_sube() -> None:
    """Solo reporta tipos cuyo conteo actual supera el baseline."""
    baseline = {"pass": 2, "continue": 1, "break": 0, "return_none": 0}
    assert evaluate({"pass": 1, "continue": 1}, baseline) == []
    assert evaluate({"pass": 3, "continue": 1}, baseline) == ["pass: 2 -> 3 (+1)"]
    assert evaluate({"pass": 2, "break": 1}, baseline) == ["break: 0 -> 1 (+1)"]


def test_count_by_kind_incluye_tipos_en_cero() -> None:
    """El conteo devuelve siempre las 4 claves estables."""
    findings = [SilentExceptFinding("a.py", 1, "pass")]
    assert count_by_kind(findings) == {
        "break": 0,
        "continue": 0,
        "pass": 1,
        "return_none": 0,
    }


def test_scan_paths_omite_tests_y_cache(tmp_path: Path) -> None:
    """Los directorios tests y __pycache__ quedan fuera por defecto."""
    for rel in ("pkg/mod.py", "tests/test_x.py", "__pycache__/x.py"):
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_SILENCIOSO_PASS, encoding="utf-8")
    findings = scan_paths(["pkg", "tests", "__pycache__"], root=tmp_path)
    assert [f.path for f in findings] == ["pkg/mod.py"]


def test_cli_escribe_baseline_y_gate_pasa(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """El CLI persiste el baseline y luego pasa el gate sin cambios."""
    _preparar_mini_repo(tmp_path)
    monkeypatch.setattr(check_silent_except, "ROOT", tmp_path)
    monkeypatch.setattr(
        check_silent_except, "BASELINE_PATH", tmp_path / "baseline.json"
    )
    assert check_silent_except.main(["--write-baseline"]) == 0
    payload = json.loads((tmp_path / "baseline.json").read_text(encoding="utf-8"))
    assert payload["pass"] == 1
    capsys.readouterr()
    assert check_silent_except.main(["--gate", "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["total"] == 1
    assert report["failures"] == []


def test_cli_gate_falla_si_aparece_except_silencioso(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Un handler silencioso nuevo hace fallar el gate con exit 1."""
    _preparar_mini_repo(tmp_path)
    monkeypatch.setattr(check_silent_except, "ROOT", tmp_path)
    monkeypatch.setattr(
        check_silent_except, "BASELINE_PATH", tmp_path / "baseline.json"
    )
    (tmp_path / "baseline.json").write_text(
        json.dumps({"break": 0, "continue": 0, "pass": 1, "return_none": 0}),
        encoding="utf-8",
    )
    mod = tmp_path / "harness" / "pkg" / "mod.py"
    mod.write_text(
        "while True:\n"
        "    try:\n        f()\n    except Exception:\n        pass\n"
        "while True:\n"
        "    try:\n        g()\n    except ValueError:\n        continue\n",
        encoding="utf-8",
    )
    assert check_silent_except.main(["--gate"]) == 1
    assert "GATE EXCEPT: FAIL" in capsys.readouterr().err


def _preparar_mini_repo(tmp_path: Path) -> None:
    """Crea un repo mínimo con un solo handler silencioso."""
    path = tmp_path / "harness" / "pkg" / "mod.py"
    path.parent.mkdir(parents=True)
    path.write_text(_SILENCIOSO_PASS, encoding="utf-8")
    (tmp_path / "scripts").mkdir()


def _handler_func(index: int, stmt: str) -> str:
    """Genera una función con un handler silencioso del tipo pedido."""
    return (
        f"def h_{index}():\n"
        "    while True:\n"
        "        try:\n"
        "            f()\n"
        "        except Exception:\n"
        f"            {stmt}\n"
    )


def test_gate_pasa_sobre_repo_actual() -> None:
    """El baseline versionado coincide con el estado actual del repo."""
    assert check_silent_except.main(["--gate"]) == 0


@given(st.lists(st.sampled_from(tuple(_KIND_BY_STMT)), max_size=6))
def test_pbt_conteo_igual_a_handlers_generados(stmts: list[str]) -> None:
    """PBT: el conteo de hallazgos iguala los handlers silenciosos generados."""
    findings = scan_source("\n".join(starmap(_handler_func, enumerate(stmts))))
    assert len(findings) == len(stmts)
    assert sum(count_by_kind(findings).values()) == len(stmts)
    assert [f.kind for f in findings] == [_KIND_BY_STMT[s] for s in stmts]
