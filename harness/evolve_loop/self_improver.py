"""
Self-improvement loop orchestrator.

Runs iterative rounds of skill improvement using the C.A.S.E. evaluator
and logs lessons to the cognition store.  Designed to support the ASI-Evolve
loop (Learn → Design → Experiment → Analyze).
"""
from __future__ import annotations

import logging
import uuid
from typing import Any

from harness.evolve_loop.cognition_sync import CognitionLesson, CognitionSync
from harness.evolve_loop.evaluator import CASEEvaluator, FullEvaluation
from harness.evolve_loop.self_improver_types import (
    ImprovementRound,
    SkillImprovementStatus,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# SelfImprover
# ---------------------------------------------------------------------------


class SelfImprover:
    """
    Orchestrates iterative improvement cycles over skills.

    Typical usage::

        improver = SelfImprover()
        improver.run_round("quant-developer", rounds=3)
        status = improver.get_status()
        improver.promote_best_snapshot("quant-developer")
    """

    def __init__(
        self,
        evaluator: CASEEvaluator | None = None,
        cognition: CognitionSync | None = None,
        recursive_harness: Any = None,
    ) -> None:
        """
        Args:
            evaluator: A ``CASEEvaluator`` instance.  Defaults to a new one.
            cognition: A ``CognitionSync`` instance.  Defaults to a new one.
            recursive_harness: Optional ``RecursiveHarness`` (Harness2) for
                task-level recursive harnessing. Lazy-created on demand.
        """
        self.evaluator = evaluator or CASEEvaluator()
        self.cognition = cognition or CognitionSync()
        self.recursive_harness = recursive_harness

        # Internal state
        self._rounds: dict[str, list[ImprovementRound]] = {}
        self._current_snapshots: dict[str, str] = {}  # skill -> snapshot_id
        self._best_scores: dict[str, float] = {}
        self._promoted: dict[str, bool] = {}

    def run_recursive_round(
        self,
        skill_name: str,
        base_harness: Any,
        executor: Any,
        *,
        proposer_fn: Any = None,
        mode: str = "parallel",
        k: int = 1,
        base_dir: Any = None,
    ) -> Any:
        """Ejecuta una ronda de recursive harnessing (Harness2) y adopta el resultado.

        Cablea ``RecursiveHarness`` al flujo de self-improvement. Si no hay
        ``recursive_harness`` inyectado, se crea uno con ``proposer_fn``.
        """
        harness = self._ensure_recursive_harness(proposer_fn, base_dir)
        from harness.harness2 import HarnessTree
        tree = (
            base_harness if isinstance(base_harness, HarnessTree)
            else HarnessTree.from_dict(base_harness or {})
        )
        result = harness.run(
            task_id=skill_name, base_harness=tree, executor=executor, mode=mode, k=k,
        )
        if result.finals:
            harness.adopt(
                f"{skill_name}-{result.finals[0]}", tree, lesson=f"recursive round {mode}",
            )
        return result

    def _ensure_recursive_harness(self, proposer_fn: Any, base_dir: Any) -> Any:
        """Crea ``RecursiveHarness`` si aun no esta inyectado.

        Args:
            proposer_fn: Funcion proponente requerida si falta el harness.
            base_dir: Directorio base para el harness.

        Returns:
            La instancia activa de ``RecursiveHarness``.

        Raises:
            ValueError: Si falta ``proposer_fn`` al crear el harness.
        """
        if self.recursive_harness is None:
            if proposer_fn is None:
                raise ValueError("proposer_fn requerido para crear RecursiveHarness")
            from harness.evolve_loop.recursive_harness import RecursiveHarness
            self.recursive_harness = RecursiveHarness(base_dir or ".", proposer_fn)
        return self.recursive_harness

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run_round(
        self,
        skill_name: str,
        rounds: int = 1,
        input_text: str | None = None,
    ) -> list[ImprovementRound]:
        """
        Run N rounds of improvement for a given skill.

        Each round:
        1. Evaluates a current "response" (either the provided input or a
           generated placeholder) using the C.A.S.E. framework.
        2. Logs the evaluation as a cognition lesson.
        3. Tracks score progression.

        Args:
            skill_name: The name of the skill to improve.
            rounds: Number of improvement rounds to run (default 1).
            input_text: Optional base response to evaluate.  If omitted,
                a templated placeholder is used.

        Returns:
            List of ``ImprovementRound`` records, one per round.
        """
        if skill_name not in self._rounds:
            self._rounds[skill_name] = []
            self._best_scores[skill_name] = 0.0
        return self._run_rounds(skill_name, rounds, input_text)

    def _run_rounds(
        self, skill_name: str, rounds: int, input_text: str | None
    ) -> list[ImprovementRound]:
        """Ejecuta ``rounds`` rondas de mejora y devuelve los registros.

        Args:
            skill_name: Nombre del skill a mejorar.
            rounds: Numero de rondas a ejecutar.
            input_text: Texto base opcional.

        Returns:
            Lista de ``ImprovementRound`` completadas.
        """
        completed: list[ImprovementRound] = []
        for _ in range(1, rounds + 1):
            round_num = len(self._rounds[skill_name]) + 1
            completed.append(self._execute_round(skill_name, round_num, input_text))
        return completed

    def _execute_round(
        self, skill_name: str, round_num: int, input_text: str | None
    ) -> ImprovementRound:
        """Ejecuta una ronda de mejora para ``skill_name``.

        Args:
            skill_name: Nombre del skill.
            round_num: Numero de ronda.
            input_text: Texto base opcional.

        Returns:
            El ``ImprovementRound`` registrado.
        """
        current_input = input_text or self._generate_input_placeholder(
            skill_name, round_num
        )
        evaluation = self.evaluator.evaluate_full(current_input)
        delta = evaluation.overall - self._best_scores.get(skill_name, 0.0)
        improved = self._simulate_improvement(current_input, evaluation, skill_name)
        lesson = self._store_lesson(skill_name, round_num, evaluation)
        improvement_round = self._build_round(
            skill_name, round_num, current_input, improved, evaluation, delta, lesson
        )
        self._rounds[skill_name].append(improvement_round)
        self._maybe_update_best(skill_name, improved, evaluation)
        self._log_round(skill_name, round_num, evaluation, delta, lesson)
        return improvement_round

    @staticmethod
    def _build_round(
        skill_name: str, round_num: int, current_input: str, improved: str,
        evaluation: FullEvaluation, delta: float, lesson: CognitionLesson,
    ) -> ImprovementRound:
        """Construye el ``ImprovementRound`` de la ronda ejecutada.

        Args:
            skill_name: Nombre del skill.
            round_num: Numero de ronda.
            current_input: Entrada evaluada en la ronda.
            improved: Respuesta mejorada simulada.
            evaluation: Evaluacion C.A.S.E. de la ronda.
            delta: Diferencia contra el mejor score previo.
            lesson: Leccion de cognition almacenada.

        Returns:
            El ``ImprovementRound`` construido.
        """
        return ImprovementRound(
            round_number=round_num, skill_name=skill_name,
            input_response=current_input, output_response=improved,
            evaluation=evaluation, score_delta=round(delta, 4), lesson=lesson,
        )

    def _maybe_update_best(
        self, skill_name: str, improved: str, evaluation: FullEvaluation
    ) -> None:
        """Actualiza mejor score y snapshot si la ronda mejora el maximo.

        Args:
            skill_name: Nombre del skill.
            improved: Respuesta mejorada simulada.
            evaluation: Evaluacion C.A.S.E. de la ronda.
        """
        if evaluation.overall > self._best_scores.get(skill_name, 0.0):
            self._best_scores[skill_name] = evaluation.overall
            snapshot_id = self._take_snapshot(skill_name, improved, evaluation)
            self._current_snapshots[skill_name] = snapshot_id

    @staticmethod
    def _log_round(
        skill_name: str, round_num: int, evaluation: FullEvaluation,
        delta: float, lesson: CognitionLesson | None,
    ) -> None:
        """Registra en log el resultado de una ronda de mejora.

        Args:
            skill_name: Nombre del skill.
            round_num: Numero de ronda.
            evaluation: Evaluacion C.A.S.E. de la ronda.
            delta: Diferencia contra el mejor score previo.
            lesson: Leccion almacenada o None.
        """
        logger.info(
            "Round %d for '%s' — score=%.2f, delta=%.2f, lesson=%s",
            round_num, skill_name, evaluation.overall, delta,
            lesson.id if lesson else "none",
        )

    def promote_best_snapshot(self, skill_name: str) -> str | None:
        """
        Promote the best-performing snapshot for a skill.

        In a full implementation this would replace the live skill definition
        with the snapshot.  Currently it logs the promotion and returns the
        snapshot ID.

        Args:
            skill_name: The skill whose best snapshot should be promoted.

        Returns:
            The snapshot ID, or ``None`` if no snapshot exists.
        """
        snapshot_id = self._current_snapshots.get(skill_name)
        if not snapshot_id:
            logger.warning(
                "No snapshot available for '%s'; cannot promote.", skill_name
            )
            return None
        best = self._best_scores.get(skill_name, 0.0)
        self._promoted[skill_name] = True
        logger.info(
            "Promoted snapshot '%s' for skill '%s' (score=%.2f).",
            snapshot_id, skill_name, best,
        )
        self._record_promotion(skill_name, snapshot_id, best)
        return snapshot_id

    def _record_promotion(
        self, skill_name: str, snapshot_id: str, best: float
    ) -> None:
        """Registra la promocion como leccion en la cognition store.

        Args:
            skill_name: Nombre del skill promovido.
            snapshot_id: Id del snapshot promovido.
            best: Mejor score C.A.S.E. del skill.
        """
        self.cognition.add_lesson(
            title=f"Snapshot promoted: {skill_name}",
            content=(
                f"Promoted snapshot {snapshot_id} for skill '{skill_name}' "
                f"with best C.A.S.E. score {best:.2f}."
            ),
            domain="self_improvement",
            tags=["promotion", skill_name, "snapshot"],
            metrics={"best_score": best, "snapshot_id": snapshot_id},
        )

    def get_status(self) -> list[SkillImprovementStatus]:
        """
        Return current improvement status for all tracked skills.

        Returns:
            List of ``SkillImprovementStatus`` dataclass instances.
        """
        statuses: list[SkillImprovementStatus] = []

        for skill_name, rounds in self._rounds.items():
            if not rounds:
                continue

            last_round = rounds[-1]
            statuses.append(
                SkillImprovementStatus(
                    skill_name=skill_name,
                    total_rounds=len(rounds),
                    best_score=self._best_scores.get(skill_name, 0.0),
                    current_score=last_round.evaluation.overall,
                    last_round_timestamp=last_round.timestamp,
                    snapshot_history=list(self._current_snapshots.keys()),
                )
            )

        return statuses

    def get_round_history(
        self, skill_name: str
    ) -> list[ImprovementRound]:
        """
        Get the full round history for a skill.

        Args:
            skill_name: The skill name.

        Returns:
            List of ``ImprovementRound`` records, or empty list.
        """
        return self._rounds.get(skill_name, [])

    def has_been_promoted(self, skill_name: str) -> bool:
        """Check whether a skill's snapshot has been promoted."""
        return self._promoted.get(skill_name, False)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _generate_input_placeholder(
        self, skill_name: str, round_num: int
    ) -> str:
        """Generate a realistic placeholder response for a skill."""
        return (
            f"As a {skill_name}, my response for round {round_num} is to "
            f"analyze the problem, propose a structured solution, implement "
            f"the necessary changes, and evaluate the trade-offs involved. "
            f"I will consider alternative approaches, assess risks, and "
            f"document lessons learned for future reference."
        )

    def _simulate_improvement(
        self, input_text: str, evaluation: FullEvaluation, skill_name: str
    ) -> str:
        """
        Simulate an improved response based on evaluation feedback.

        In production this would call an LLM or apply a transformation rule.
        Here we simply append a reflection paragraph.
        """
        improvements = self._improvement_messages(evaluation)
        suffix = " ".join(improvements) if improvements else (
            "I have addressed the C.A.S.E. dimensions and improved the response."
        )
        return f"{input_text}\n\n[Improved round]: {suffix}"

    @staticmethod
    def _improvement_messages(evaluation: FullEvaluation) -> list[str]:
        """Sugiere mejoras segun las dimensiones C.A.S.E. debiles.

        Args:
            evaluation: Evaluacion C.A.S.E. de la ronda.

        Returns:
            Lista de mensajes de mejora para dimensiones con score < 0.3.
        """
        improvements: list[str] = []
        if evaluation.clarify.score < 0.3:
            improvements.append(
                "I will clarify the requirements and constraints more thoroughly."
            )
        if evaluation.architect.score < 0.3:
            improvements.append(
                "I will design a clearer architecture with defined components."
            )
        if evaluation.solve.score < 0.3:
            improvements.append(
                "I will provide concrete implementation steps and code examples."
            )
        if evaluation.evaluate.score < 0.3:
            improvements.append(
                "I will evaluate trade-offs, risks, and alternative approaches."
            )
        return improvements

    def _store_lesson(
        self, skill_name: str, round_num: int, evaluation: FullEvaluation
    ) -> CognitionLesson:
        """Persist the round result as a cognition lesson."""
        domain = f"self_improvement.{skill_name}"
        tags = ["self_improvement", skill_name, f"round_{round_num}"]
        scores = {
            "clarify": evaluation.clarify.score,
            "architect": evaluation.architect.score,
            "solve": evaluation.solve.score,
            "evaluate": evaluation.evaluate.score,
        }
        content = self._lesson_content(skill_name, round_num, evaluation, scores)
        metrics = {
            "round": round_num,
            "overall_score": evaluation.overall,
            **{f"case_{k}": v for k, v in scores.items()},
        }
        return self.cognition.add_lesson(
            title=f"Evolve round {round_num}: {skill_name}",
            content=content, domain=domain, tags=tags, metrics=metrics,
        )

    @staticmethod
    def _lesson_content(
        skill_name: str, round_num: int, evaluation: FullEvaluation,
        scores: dict[str, float],
    ) -> str:
        """Compone el contenido textual de la leccion de una ronda.

        Args:
            skill_name: Nombre del skill.
            round_num: Numero de ronda.
            evaluation: Evaluacion C.A.S.E. de la ronda.
            scores: Scores por dimension C.A.S.E.

        Returns:
            Contenido de la leccion para la cognition store.
        """
        weakest = min(scores, key=scores.get)
        strongest = max(scores, key=scores.get)
        return (
            f"C.A.S.E. evaluation for {skill_name} round {round_num}.\n"
            f"Overall score: {evaluation.overall:.2f}\n"
            f"Strongest dimension: {strongest} ({scores[strongest]:.2f})\n"
            f"Weakest dimension: {weakest} ({scores[weakest]:.2f})\n"
        )

    def _take_snapshot(
        self,
        skill_name: str,
        response: str,
        evaluation: FullEvaluation,
    ) -> str:
        """
        Create a snapshot of the current best state.

        Returns:
            A unique snapshot identifier.
        """
        snapshot_id = f"snap_{skill_name}_{uuid.uuid4().hex[:8]}"
        self._record_snapshot(skill_name, response, evaluation, snapshot_id)
        logger.info(
            "Snapshot '%s' taken for '%s' (score=%.2f).",
            snapshot_id, skill_name, evaluation.overall,
        )
        return snapshot_id

    def _record_snapshot(
        self, skill_name: str, response: str,
        evaluation: FullEvaluation, snapshot_id: str,
    ) -> None:
        """Guarda la leccion snapshot en la cognition store.

        Args:
            skill_name: Nombre del skill.
            response: Respuesta mejorada congelada.
            evaluation: Evaluacion C.A.S.E. asociada.
            snapshot_id: Id unico del snapshot.
        """
        self.cognition.add_lesson(
            title=f"Snapshot: {skill_name} ({evaluation.overall:.2f})",
            content=response,
            domain="self_improvement.snapshots",
            tags=["snapshot", skill_name, "best"],
            metrics={
                "snapshot_id": snapshot_id,
                "score": evaluation.overall,
            },
        )
