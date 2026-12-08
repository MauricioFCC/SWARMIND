"""quality — pirámide inversa de confianza (correcciones → checks, evidencia).

WHAT: convierte correcciones recurrentes de review en checks deterministas y
describe las features del harness como comandos ejecutables con evidencia.

WHY: a medida que el volumen de cambios crece, el tiempo de ingeniería debe ir
a APIs y análisis estático (la base ancha de la pirámide), no a prosa.

WHERE: `harness/quality/review_rules.py` y `harness/quality/feature_map.py`.
"""

from __future__ import annotations

from .feature_map import (
    EvidenceBundle,
    Feature,
    default_feature_map,
    find_feature,
    load_feature_map,
    render_evidence,
    run_feature,
)
from .review_rules import (
    DEFAULT_RULES,
    EnforcementLayer,
    Finding,
    ReviewRule,
    render_findings,
    scan_paths,
    scan_text,
)

__all__ = [
    "DEFAULT_RULES",
    "EnforcementLayer",
    "EvidenceBundle",
    "Feature",
    "Finding",
    "ReviewRule",
    "default_feature_map",
    "find_feature",
    "load_feature_map",
    "render_evidence",
    "render_findings",
    "run_feature",
    "scan_paths",
    "scan_text",
]
