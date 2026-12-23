"""Tipos, hooks y operadores de trayectoria del loop de mineria alpha.

Submodulo de ``mining_loop.py`` (SP-18): constantes, dataclasses, aliases
de hooks, ``mutate`` y ``crossover``. La fachada re-exporta la API.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from harness.alpha_mining.alpha_zoo import ZooEntry
from harness.alpha_mining.factor_dsl import MAX_NODES, Expr
from harness.alpha_mining.factor_eval import DEFAULT_MIN_ABS_IC

#: Score minimo de alineacion hipotesis-factor (AlphaAgent mecanismo ii).
ALIGNMENT_MIN = 0.5
#: Motivos de feedback maximos que se arrastran al siguiente contexto.
MAX_FEEDBACK = 6
#: Constante de exploracion UCT por defecto (sqrt(2) de AlphaZero lineage).
DEFAULT_EXPLORATION = 1.41


__all__ = [
    "ALIGNMENT_MIN",
    "DEFAULT_EXPLORATION",
    "DEFAULT_MIN_ABS_IC",
    "MAX_FEEDBACK",
    "MAX_NODES",
    "AlignmentHook",
    "ConstructHook",
    "LoopConfig",
    "MCTSResult",
    "MiningContext",
    "ReflectHook",
    "Role",
    "RoundReport",
    "SignalHook",
    "Trajectory",
    "TrajectoryStep",
    "crossover",
    "mutate",
]


class Role(str, Enum):
    """Roles del bucle cerrado (NVIDIA signal/code/eval)."""

    SIGNAL = "signal"
    CODE = "code"
    EVAL = "eval"


@dataclass(frozen=True)
class MiningContext:
    """Bundle de prompt dinamico entregado a las hooks (Hubble dynamic prompt).

    Attributes:
        hypothesis: Hipotesis o blueprint de la iteracion.
        round_index: Ronda de mineria.
        forbidden_genes: Genes abstractos prohibidos (FSA anti-crowding).
        feedback: Rechazos accionables de iteraciones previas.
        max_nodes: Limite de complejidad para el generador.
    """

    hypothesis: str
    round_index: int
    forbidden_genes: frozenset[str]
    feedback: tuple[str, ...]
    max_nodes: int = MAX_NODES


@dataclass(frozen=True)
class LoopConfig:
    """Parametros del loop (SSOT del experimento, patron NVIDIA config.yml).

    Attributes:
        seed: Semilla documentada para hooks LLM del caller.
        pool_size: Hipotesis de la inicializacion diversificada.
        exploration: Constante de exploracion UCT.
        min_originality: Similitud maxima vs el zoo.
        max_nodes: Limite de nodos del AST.
        per_family_cap: Cuota por familia en el top-k del zoo.
        ic_threshold: |RankIC| minimo de aceptacion.
        branching: Hermanos maximos por nodo en el arbol MCTS (UCT con
            exploracion real: un nodo con capacidad expande aqui mismo,
            si no desciende por el hijo UCT).
        forbidden_genes: Genes abstractos prohibidos (FSA).
    """

    seed: int = 42
    pool_size: int = 3
    exploration: float = DEFAULT_EXPLORATION
    min_originality: float = 0.8
    max_nodes: int = MAX_NODES
    per_family_cap: int = 2
    ic_threshold: float = DEFAULT_MIN_ABS_IC
    branching: int = 2
    forbidden_genes: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class RoundReport:
    """Resultado de una ronda de mineria.

    Attributes:
        accepted: Entradas que entraron al zoo.
        rejected: Pares (formula, reason) de generaciones rechazadas.
    """

    accepted: tuple[ZooEntry, ...]
    rejected: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class TrajectoryStep:
    """Segmento de una trayectoria de mineria (QuantaAlpha).

    Attributes:
        role: Rol del segmento (signal/code/eval).
        payload: Contenido textual del segmento.
    """

    role: Role
    payload: str


@dataclass(frozen=True)
class Trajectory:
    """Trayectoria end-to-end de mineria (QuantaAlpha: unidad de evolucion).

    Attributes:
        hypothesis: Hipotesis del segmento signal.
        formula: Formula canonica del segmento code (si existe).
        steps: Segmentos en orden.
        reward: Recompensa observable (score del eval).
    """

    hypothesis: str
    formula: str | None
    steps: tuple[TrajectoryStep, ...]
    reward: float


@dataclass(frozen=True)
class MCTSResult:
    """Resultado determinista de ``search_mcts``.

    Attributes:
        best: Formula con mayor score propio observado.
        best_score: Score del mejor nodo.
        visited: Expansiones/evaluaciones realizadas.
        accepted: Formulas que pasaron el eval en la busqueda.
    """

    best: Expr | None
    best_score: float
    visited: int
    accepted: tuple[str, ...]


#: Hook de señal: (round, variante) -> hipotesis textual.
SignalHook = Callable[[int, int], str]
#: Hook de construccion: (ctx, blueprint) -> AST JSON validado por sandbox.
ConstructHook = Callable[[MiningContext, str], Mapping[str, Any]]
#: Hook de reflexión: segmento fallido -> payload reescrito.
ReflectHook = Callable[[TrajectoryStep], str]
#: Hook de alineacion: (hipotesis, formula) -> score [0, 1] (LLM).
AlignmentHook = Callable[[str, str], float]


def mutate(traj: Trajectory, reflect_hook: ReflectHook) -> Trajectory:
    """Mutacion segment-local (QuantaAlpha): reescribe SOLO el paso fallido.

    Args:
        traj: Trayectoria original (intacta: frozen).
        reflect_hook: Reflexion que reescribe el ultimo segmento.

    Returns:
        Trayectoria con el ultimo payload reescrito; el resto es idéntico.
    """
    if not traj.steps:
        return traj
    last = traj.steps[-1]
    rewritten = TrajectoryStep(role=last.role, payload=reflect_hook(last))
    return Trajectory(
        hypothesis=traj.hypothesis,
        formula=traj.formula,
        steps=traj.steps[:-1] + (rewritten,),
        reward=traj.reward,
    )


def crossover(better: Trajectory, worse: Trajectory) -> Trajectory:
    """Crossover de segmentos (QuantaAlpha): hipotesis del mejor + formula del otro.

    Args:
        better: Padre de mayor recompensa (aporta la hipotesis).
        worse: Padre de menor recompensa (aporta la formula).

    Returns:
        Descendiente con segmentos recombinados y reward 0 (sin evaluar).
    """
    steps = better.steps[:-1] + worse.steps[-1:] if better.steps and worse.steps else better.steps
    return Trajectory(
        hypothesis=better.hypothesis,
        formula=worse.formula,
        steps=steps,
        reward=0.0,
    )
