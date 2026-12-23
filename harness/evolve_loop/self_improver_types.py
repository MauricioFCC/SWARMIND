"""Tipos de datos del loop de self-improvement (reexportados por self_improver)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from harness.evolve_loop.cognition_sync import CognitionLesson
from harness.evolve_loop.evaluator import FullEvaluation


@dataclass
class ImprovementRound:
    """Records the result of a single improvement round."""

    round_number: int
    skill_name: str
    input_response: str
    output_response: str
    evaluation: FullEvaluation
    score_delta: float  # improvement over previous round
    lesson: CognitionLesson | None = None
    timestamp: str = ""

    def __post_init__(self) -> None:
        """Post init."""
        if not self.timestamp:
            self.timestamp = datetime.now(UTC).isoformat()


@dataclass
class SkillImprovementStatus:
    """Aggregate status for a skill being improved."""

    skill_name: str
    total_rounds: int
    best_score: float
    current_score: float
    last_round_timestamp: str
    snapshot_history: list[str] = field(default_factory=list)
