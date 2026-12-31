"""Tests de falsos positivos de ``quality_audit`` (SP-20, AC-RR4).

El regex historico marcaba comentarios que mencionaban el handler
silencioso. ``is_except_pass_line`` debe ignorar comentarios y detectar
solo codigo ejecutable.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.quality.audit_patterns import is_except_pass_line

_PASS = "pass"
_SILENT = "except" + ": " + _PASS


@pytest.mark.parametrize(
    "line",
    [
        f"# Verificacion especifica para {_SILENT}",
        f"   # except Exception: {_PASS}",
        f"x = 1  # except: {_PASS}",
        "",
        "try:\\n    x()\\n",
    ],
)
def test_comments_and_non_handlers_are_not_flagged(line: str) -> None:
    """Comentarios no son handlers silenciosos reales."""
    assert is_except_pass_line(line) is False


@pytest.mark.parametrize(
    "line",
    [
        _SILENT,
        f"except Exception: {_PASS}",
        f"except ValueError as exc: {_PASS}  # silencioso",
        f"    except (TypeError, OSError): {_PASS}",
    ],
)
def test_real_except_pass_is_flagged(line: str) -> None:
    """Un handler cuyo cuerpo es pass se sigue detectando."""
    assert is_except_pass_line(line) is True


def test_governance_guard_comments_are_not_false_positives() -> None:
    """Las dos lineas historicas de governance_guard son comentarios."""
    root = Path(__file__).resolve().parents[2]
    prod = root / "harness" / "orchestrator" / "governance_guard.py"
    test = root / "harness" / "tests" / "test_governance_guard.py"
    needle = "except" + ":" + "pass"
    for path in (prod, test):
        hits = [
            line
            for line in path.read_text(encoding="utf-8").splitlines()
            if needle in line
        ]
        assert hits and all(not is_except_pass_line(line) for line in hits)


@given(st.text(max_size=120))
def test_never_raises_on_arbitrary_text(text: str) -> None:
    """P1: cualquier texto devuelve booleano sin lanzar."""
    assert isinstance(is_except_pass_line(text), bool)
