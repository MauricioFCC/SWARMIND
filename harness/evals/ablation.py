"""ablation.py — ablación de componentes y perfil swarmind-lite (SP-05).

WHAT: modela perfiles de harness (qué componentes están activos) y mide el
efecto marginal de apagar cada uno frente al perfil completo.

WHY: sin ablación no se sabe qué componente del harness aporta valor real
(arXiv:2607.12227, 2602.12670). El perfil ``swarmind-lite`` es la línea base
sin memoria, verificación, skills, router ni delegación.

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``. El ejecutor es inyectado.

Complejidad: O(|perfiles| x |tareas| x trials).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace

#: Componentes ablatables del harness.
COMPONENTS: tuple[str, ...] = ("memory", "verification", "skills", "router", "delegation")


@dataclass(frozen=True)
class HarnessProfile:
    """Perfil de componentes activos.

    Args:
        name: Nombre legible del perfil.
        memory: Memoria persistente activa.
        verification: Gates de verificación activos.
        skills: Skills cargadas.
        router: Enrutamiento de modelos activo.
        delegation: Delegación/fan-out activo.
        ablated: Componente apagado respecto al completo (None si no aplica).
    """

    name: str = "full"
    memory: bool = True
    verification: bool = True
    skills: bool = True
    router: bool = True
    delegation: bool = True
    ablated: str | None = None

    def enabled(self) -> tuple[str, ...]:
        """Lista de componentes activos.

        Returns:
            Tupla de nombres de componentes en True.
        """
        return tuple(component for component in COMPONENTS if getattr(self, component))


#: Perfil completo (todas las capacidades).
FULL_PROFILE = HarnessProfile()

#: Perfil mínimo sin memoria, verificación, skills, router ni delegación.
LITE_PROFILE = HarnessProfile(
    name="swarmind-lite",
    memory=False,
    verification=False,
    skills=False,
    router=False,
    delegation=False,
)

#: Ejecutor inyectado: (task_id, perfil, trial) -> pass/fail.
AblationExecutor = Callable[[str, HarnessProfile, int], bool]


@dataclass(frozen=True)
class AblationResult:
    """Resultado de un perfil en la matriz de ablación.

    Args:
        profile: Nombre del perfil.
        dropped_component: Componente apagado (None para el perfil base).
        passed: Trials aprobados.
        total: Trials ejecutados.
        pass_rate: passed / total.
        delta_pp: Diferencia en puntos porcentuales respecto al perfil base.
    """

    profile: str
    dropped_component: str | None
    passed: int
    total: int
    pass_rate: float
    delta_pp: float


@dataclass(frozen=True)
class AblationReport:
    """Reporte de la matriz de ablación.

    Args:
        baseline_profile: Nombre del perfil de referencia.
        results: Resultados por perfil.
    """

    baseline_profile: str
    results: tuple[AblationResult, ...]

    def ranking(self) -> tuple[AblationResult, ...]:
        """Ordena perfiles por pass rate descendente (desempate por nombre).

        Returns:
            Tupla ordenada de resultados.
        """
        return tuple(sorted(self.results, key=lambda item: (-item.pass_rate, item.profile)))


def drop_component(profile: HarnessProfile, component: str) -> HarnessProfile:
    """Devuelve una copia del perfil con un componente apagado.

    Args:
        profile: Perfil base.
        component: Componente a apagar.

    Returns:
        Nuevo perfil con ``ablated=component``.

    Raises:
        ValueError: Si el componente no existe.
    """
    if component not in COMPONENTS:
        raise ValueError(f"componente desconocido: {component!r}")
    return replace(profile, name=f"{profile.name}-minus-{component}", ablated=component, **{component: False})


def ablation_matrix(base: HarnessProfile = FULL_PROFILE) -> tuple[HarnessProfile, ...]:
    """Construye un perfil por cada componente apagado.

    Args:
        base: Perfil de partida.

    Returns:
        Tupla de perfiles (uno por componente en ``COMPONENTS``).
    """
    return tuple(drop_component(base, component) for component in COMPONENTS)


def _validate_ablation(profiles: Sequence[HarnessProfile], task_ids: Sequence[str], trials: int) -> None:
    """Valida entradas de la ablación.

    Args:
        profiles: Perfiles a ejecutar.
        task_ids: Tareas.
        trials: Repeticiones por tarea.

    Raises:
        ValueError: Si hay entradas inválidas o nombres duplicados.
    """
    names = [profile.name for profile in profiles]
    if not profiles or not task_ids or trials < 1 or len(names) != len(set(names)):
        raise ValueError("run_ablation invalido: perfiles/tareas no vacios, nombres unicos, trials >= 1")


def _run_profile(
    profile: HarnessProfile,
    task_ids: Sequence[str],
    executor: AblationExecutor,
    trials: int,
) -> tuple[int, int]:
    """Ejecuta un perfil sobre todas las tareas y trials.

    Args:
        profile: Perfil a evaluar.
        task_ids: Tareas.
        executor: Callable inyectado.
        trials: Repeticiones por tarea.

    Returns:
        ``(passed, total)``.
    """
    passed = sum(1 for task_id in task_ids for trial in range(trials) if bool(executor(task_id, profile, trial)))
    return passed, len(task_ids) * trials


def _profile_result(
    profile: HarnessProfile,
    task_ids: Sequence[str],
    executor: AblationExecutor,
    trials: int,
    base_rate: float,
) -> AblationResult:
    """Evalúa un perfil frente a la tasa base.

    Args:
        profile: Perfil a evaluar.
        task_ids: Tareas.
        executor: Callable inyectado.
        trials: Trials por tarea.
        base_rate: Pass rate de la línea base.

    Returns:
        ``AblationResult`` con delta en pp.
    """
    passed, total = _run_profile(profile, task_ids, executor, trials)
    rate = round(passed / total, 6)
    delta = round((rate - base_rate) * 100.0, 4)
    return AblationResult(profile.name, profile.ablated, passed, total, rate, delta)


def run_ablation(
    profiles: Sequence[HarnessProfile],
    task_ids: Sequence[str],
    executor: AblationExecutor,
    *,
    trials: int = 1,
) -> AblationReport:
    """Mide cada perfil frente al perfil base (el primero de ``profiles``).

    Args:
        profiles: Perfiles; el primero es la línea base.
        task_ids: Tareas no vacías.
        executor: Callable ``(task_id, perfil, trial) -> bool``.
        trials: Repeticiones por tarea (>=1).

    Returns:
        ``AblationReport`` con delta en pp frente a la base.

    Raises:
        ValueError: Si las entradas son inválidas.
    """
    _validate_ablation(profiles, task_ids, trials)
    base_passed, base_total = _run_profile(profiles[0], task_ids, executor, trials)
    base_rate = base_passed / base_total
    results = tuple(_profile_result(profile, task_ids, executor, trials, base_rate) for profile in profiles)
    return AblationReport(profiles[0].name, results)


def marginal_loss_pp(report: AblationReport, component: str) -> float:
    """Cuánto cae el pass rate al apagar un componente (en pp).

    Args:
        report: Reporte de ablación.
        component: Componente apagado.

    Returns:
        Pérdida en pp (``-delta_pp`` del perfil que lo apaga).

    Raises:
        KeyError: Si el reporte no contiene ese componente.
    """
    matches = [item for item in report.results if item.dropped_component == component]
    if not matches:
        raise KeyError(f"componente sin ablacion en el reporte: {component}")
    return -matches[0].delta_pp


__all__ = [
    "COMPONENTS",
    "FULL_PROFILE",
    "LITE_PROFILE",
    "AblationExecutor",
    "AblationReport",
    "AblationResult",
    "HarnessProfile",
    "ablation_matrix",
    "drop_component",
    "marginal_loss_pp",
    "run_ablation",
]
