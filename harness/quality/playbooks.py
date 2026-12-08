"""playbooks.py — Router por intención y plan verificable (pstack adaptado).

WHAT: convierte una tarea en un playbook (investigation, bug-fix, perf,
feature, refactor, prototype, shipping) con pasos, evidencia exigida y
principios que lo gobiernan, sin invocar un modelo.

WHY: pstack (`/poteto-mode`) demuestra que enrutar por intención y exigir
evidencia por paso reduce el «slop»; SWARMIND ya tiene los códigos y la
evidencia (`feature_map`), faltaba el router.

WHERE: `scripts/plan.py` (CLI); research en
`docs/research/frontier-2026-12-08-slop-quality.md` (anexo A3).

Coste: O(T·K) con K=7 playbooks y triggers constantes; sin red, sin IA.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Máximo de palabras del goal que se reafirma (evita eco infinito).
MAX_GOAL_CHARS = 240


@dataclass(frozen=True)
class Playbook:
    """Workflow mínimo para una intención.

    Args:
        id: Identificador estable.
        stage: Etapa del SDLC (`investigate`, `build`, `verify`, `ship`).
        triggers: Subcadenas (minúsculas) que activan el playbook.
        steps: Pasos ordenados.
        evidence: Evidencia exigida para declarar terminado.
        principles: Principios pstack que gobiernan el playbook.
    """

    id: str
    stage: str
    triggers: tuple[str, ...]
    steps: tuple[str, ...]
    evidence: tuple[str, ...]
    principles: tuple[str, ...]


PLAYBOOKS: tuple[Playbook, ...] = (
    Playbook(
        id="bug-fix",
        stage="verify",
        triggers=("bug", "falla", "error", "repro", "regresion", "no funciona"),
        steps=(
            "Reproduce el defecto y guarda el fallo como evidencia",
            "Traza la causa raiz (premisa compartida si hubo fixes previos)",
            "Aplica el cambio mas pequeno que elimina la causa",
            "Convierte la reproduccion en test que falla antes y pasa despues",
        ),
        evidence=(
            "Salida del test antes (rojo) y despues (verde)",
            "Log o artefacto de la reproduccion real",
        ),
        principles=("fix-root-causes", "test-behavior-not-implementation", "prove-it-works"),
    ),
    Playbook(
        id="perf",
        stage="verify",
        triggers=("lento", "lenta", "latencia", "perf", "benchmark", "p95", "optimiza"),
        steps=(
            "Mide la linea base con un comando repetible",
            "Perfila y nombra el limitante real",
            "Cambia una sola cosa y vuelve a medir",
            "Reporta el numero con su limitante y el comando de reproduccion",
        ),
        evidence=(
            "Antes/despues con el mismo comando y hardware",
            "Explicacion de que limita la metrica",
        ),
        principles=("explain-the-number", "prove-it-works"),
    ),
    Playbook(
        id="refactor",
        stage="build",
        triggers=("refactor", "renombra", "mueve", "extrae", "simplifica"),
        steps=(
            "Caracteriza la conducta observable con tests",
            "Cambia la forma en un solo movimiento coherente",
            "Prueba equivalencia de conducta",
            "Borra el codigo legacy y sus llamadas en la misma ola",
        ),
        evidence=(
            "Tests de conducta antes y despues",
            "Busqueda de referencias que demuestre el borrado",
        ),
        principles=("subtract-before-you-add", "migrate-callers-then-delete-legacy-apis"),
    ),
    Playbook(
        id="prototype",
        stage="design",
        triggers=("prototipo", "prototype", "spike", "prueba de concepto", "poc"),
        steps=(
            "Define la pregunta que el prototipo debe responder",
            "Construye dos o tres variantes descartables",
            "Observa y decide con evidencia",
            "Borra el prototipo y registra la decision",
        ),
        evidence=(
            "Comparacion de las variantes",
            "Decision escrita con la razon",
        ),
        principles=("exhaust-the-design-space", "build-the-lever"),
    ),
    Playbook(
        id="shipping",
        stage="ship",
        triggers=("pr", "merge", "aterriza", "ship", "publica", "release"),
        steps=(
            "Verifica la pila completa con evidencia fresca",
            "Revisa el paquete de revision ciega",
            "Abre el PR con Problem/Solution/AC/Risk",
            "Aterriza de abajo hacia arriba solo si todo esta verde",
        ),
        evidence=(
            "Evidencia de features o tests del head",
            "Paquete de revision ciega aprobado",
        ),
        principles=("prove-it-works", "sequence-work-into-verifiable-units"),
    ),
    Playbook(
        id="investigation",
        stage="investigate",
        triggers=("como ", "por que", "explica", "investiga", "revisa", "entiende"),
        steps=(
            "Lee el codigo y cita archivo:linea",
            "Responde la pregunta sin modificar nada",
            "Nombra el riesgo o la duda que queda",
        ),
        evidence=("Citas archivo:linea", "Conclusion con incertidumbre explicita"),
        principles=("guard-the-context-window", "prove-it-works"),
    ),
    Playbook(
        id="feature",
        stage="build",
        triggers=("implementa", "anade", "agrega", "feature", "nueva", "soporta"),
        steps=(
            "Nombra la forma de los datos antes de la logica",
            "Haz el cambio mas pequeno que cumple el criterio",
            "Escribe el test de conducta que lo demuestra",
            "Documenta la decision y el criterio de salida",
        ),
        evidence=("Criterio de aceptacion mapeado a un test", "Salida real del test"),
        principles=("foundational-thinking", "laziness-protocol"),
    ),
)

#: Playbook por defecto cuando no hay señal.
DEFAULT_PLAYBOOK = "feature"


def select_playbook(task: str) -> Playbook:
    """Elige el playbook por intención (determinista).

    Args:
        task: Texto de la tarea.

    Returns:
        El playbook cuyo trigger aparece antes en el texto; si hay empate gana
        el orden de ``PLAYBOOKS``; sin señal, ``feature``.
    """
    lowered = task.lower()
    best: tuple[int, int, Playbook] | None = None
    for index, playbook in enumerate(PLAYBOOKS):
        positions = [lowered.find(trigger) for trigger in playbook.triggers if trigger in lowered]
        if not positions:
            continue
        candidate = (min(positions), index, playbook)
        if best is None or candidate[:2] < best[:2]:
            best = candidate
    if best is None:
        return next(item for item in PLAYBOOKS if item.id == DEFAULT_PLAYBOOK)
    return best[2]


def _goal(task: str) -> str:
    """Normaliza el goal reafirmado.

    Args:
        task: Texto original.

    Returns:
        Goal en una línea, acotado a ``MAX_GOAL_CHARS``.
    """
    compact = " ".join(task.split())
    return compact[:MAX_GOAL_CHARS]


def render_plan(task: str, playbook: Playbook) -> str:
    """Renderiza el plan verificable de una tarea.

    Args:
        task: Tarea original.
        playbook: Playbook elegido.

    Returns:
        Markdown determinista (sin fecha, host ni rutas).
    """
    lines = [
        f"# Plan — {playbook.id}",
        "",
        f"**Goal:** {_goal(task)}",
        "",
        "## Pasos",
        "",
    ]
    lines += [f"{index}. {step}" for index, step in enumerate(playbook.steps, 1)]
    lines += ["", "## Evidencia exigida", ""]
    lines += [f"- {item}" for item in playbook.evidence]
    lines += ["", "## Principios", ""]
    lines += [f"- {item}" for item in playbook.principles]
    lines.append("")
    return "\n".join(lines)


__all__ = [
    "DEFAULT_PLAYBOOK",
    "MAX_GOAL_CHARS",
    "PLAYBOOKS",
    "Playbook",
    "render_plan",
    "select_playbook",
]
