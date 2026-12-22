"""Patrones de auditoria compartidos por ``scripts/quality_audit.py`` (SP-20).

WHAT: decide si una linea de codigo contiene un handler silencioso real
(``except`` cuyo cuerpo es ``pass``), ignorando comentarios.

WHY: el regex historico de ``quality_audit`` marcaba comentarios que
mencionaban ese patron (2 falsos positivos en ``governance_guard`` y su
test). La exclusion debe estar cubierta por tests unitarios, no por una lista
negra manual.

WHERE: ``harness/quality/audit_patterns.py``; consumido por
``scripts/quality_audit.py`` y ``harness/tests/test_quality_audit_patterns.py``.

Coste: O(L) por linea con regex constante.
"""

from __future__ import annotations

import re

_EXCEPT_PASS_RE = re.compile(r"except\s*.*:\s*pass\s*$")


def is_except_pass_line(line: str) -> bool:
    """Indica si una linea contiene un handler ``except`` con ``pass``.

    Args:
        line: Linea de codigo fuente.

    Returns:
        True si, quitando comentarios, queda un handler ``except`` cuyo
        cuerpo es ``pass``. Una linea que solo es comentario devuelve False.
    """
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return False
    code = stripped.split("#", 1)[0].strip()
    return _EXCEPT_PASS_RE.search(code) is not None
