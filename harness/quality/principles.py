"""principles.py — Los 24 principios de pstack mapeados a la SSOT de SWARMIND.

WHAT: cada principio con nombre (p. ej. «prove it works») se registra con su
regla y los códigos N1 que ya lo gobiernan en SWARMIND. Sirve para citar el
principio y la decisión que cambió, sin duplicar doctrina.

WHY: pstack (Lauren Tan, 2026) demuestra que un vocabulario corto de principios
con nombre redirige al agente mejor que un párrafo; SWARMIND ya tiene los
códigos, faltaba la trazabilidad.

WHERE: `harness/quality/principles.py`; consumido por `playbooks.py`.
Research: `docs/research/frontier-2026-12-08-slop-quality.md` (anexo A2).

Coste: O(P) con P=24 constante; sin I/O ni dependencias.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Principle:
    """Principio con nombre y sus códigos N1.

    Args:
        name: Nombre kebab-case (el que se cita para dirigir).
        stage: Etapa del SDLC donde aplica.
        rule: Regla en una línea.
        codes: Códigos N1 que la gobiernan (≥1).
    """

    name: str
    stage: str
    rule: str
    codes: tuple[str, ...]


PSTACK_PRINCIPLES: tuple[Principle, ...] = (
    Principle(
        "laziness-protocol",
        "core",
        "borra y haz el cambio mas pequeno que resuelve el problema",
        ("ARQ", "CMP"),
    ),
    Principle(
        "foundational-thinking",
        "design",
        "elige las estructuras de datos antes de escribir logica",
        ("CPD", "DOM"),
    ),
    Principle(
        "redesign-from-first-principles",
        "design",
        "integra el requisito como si hubiera estado desde el dia uno",
        ("DEC", "ARQ"),
    ),
    Principle(
        "attack-the-premise",
        "verify",
        "escribe la premisa comun de dos o mas fixes fallidos y pruebala",
        ("ADV", "FAIL"),
    ),
    Principle(
        "subtract-before-you-add",
        "build",
        "quita peso muerto antes de construir encima",
        ("ARQ", "ATM"),
    ),
    Principle(
        "minimize-reader-load",
        "build",
        "menos capas y estado oculto para el lector",
        ("CLR", "FSZ"),
    ),
    Principle(
        "outcome-oriented-execution",
        "build",
        "converge al diseno objetivo, no a compatibilidades desechables",
        ("FDE", "DEC"),
    ),
    Principle(
        "experience-first",
        "design",
        "el resultado del usuario por encima de la comodidad de implementacion",
        ("FDE",),
    ),
    Principle(
        "exhaust-the-design-space",
        "design",
        "dos o tres prototipos cuando no hay precedente",
        ("EDV", "ADV"),
    ),
    Principle(
        "build-the-lever",
        "build",
        "construye el script que hace o prueba el trabajo, re-ejecutable",
        ("AUT", "TST"),
    ),
    Principle(
        "model-the-domain",
        "design",
        "reglas repetidas en una estructura, no en condicionales dispersos",
        ("DOM", "DEC"),
    ),
    Principle(
        "boundary-discipline",
        "build",
        "valida en el borde y confia en los tipos internos",
        ("VAL", "CLA"),
    ),
    Principle(
        "type-system-discipline",
        "build",
        "haz ilegal el estado ilegal",
        ("TYP", "VAL"),
    ),
    Principle(
        "make-operations-idempotent",
        "build",
        "los reintentos convergen al mismo estado",
        ("IDP",),
    ),
    Principle(
        "migrate-callers-then-delete-legacy-apis",
        "build",
        "migra y borra el API legacy en una sola ola",
        ("ATM", "DEC"),
    ),
    Principle(
        "separate-before-serializing-shared-state",
        "build",
        "quita el sharing antes de anadir coordinacion",
        ("OWN", "SBX"),
    ),
    Principle(
        "prove-it-works",
        "verify",
        "verifica el artefacto real, no un proxy",
        ("GATE", "EDV"),
    ),
    Principle(
        "fix-root-causes",
        "verify",
        "reproduce y traza la causa antes de cambiar codigo",
        ("FAIL", "FST"),
    ),
    Principle(
        "sequence-work-into-verifiable-units",
        "verify",
        "cada unidad termina en un check antes de la siguiente",
        ("ATM", "HIT"),
    ),
    Principle(
        "test-behavior-not-implementation",
        "verify",
        "el test falla con la conducta observable, no con los internos",
        ("AAA", "TST"),
    ),
    Principle(
        "explain-the-number",
        "verify",
        "nombra que limita la metrica antes de creerla o reportarla",
        ("EDV", "GATE"),
    ),
    Principle(
        "guard-the-context-window",
        "delegate",
        "lectura masiva a subagentes; hallazgos al chat principal",
        ("CEN", "TKN"),
    ),
    Principle(
        "never-block-on-the-human",
        "delegate",
        "avanza en lo reversible y presenta el resultado",
        ("FDE", "FRC"),
    ),
    Principle(
        "encode-lessons-in-structure",
        "meta",
        "convierte el consejo repetido dos veces en lint, check o script",
        ("AUT", "AGR"),
    ),
)


def _by_name() -> dict[str, Principle]:
    """Índice por nombre.

    Returns:
        Mapa nombre -> principio.
    """
    return {principle.name: principle for principle in PSTACK_PRINCIPLES}


def unmapped_principles() -> tuple[str, ...]:
    """Principios sin ningún código N1.

    Returns:
        Nombres sin mapeo (vacío si todos están cubiertos).
    """
    return tuple(principle.name for principle in PSTACK_PRINCIPLES if not principle.codes)


def principles_for(code: str) -> tuple[Principle, ...]:
    """Principios que gobiernan un código N1.

    Args:
        code: Código N1 (p. ej. ``GATE``).

    Returns:
        Principios que citan ese código.
    """
    return tuple(principle for principle in PSTACK_PRINCIPLES if code in principle.codes)


def principle(name: str) -> Principle | None:
    """Busca un principio por nombre.

    Args:
        name: Nombre kebab-case.

    Returns:
        El principio o ``None``.
    """
    return _by_name().get(name)


def render_table() -> str:
    """Renderiza el mapa principio → códigos como markdown.

    Returns:
        Tabla determinista (sin fecha ni rutas).
    """
    lines = [
        "| Principio | Etapa | Regla | Codigos N1 |",
        "|---|---|---|---|",
    ]
    for item in PSTACK_PRINCIPLES:
        codes = ", ".join(item.codes)
        lines.append(f"| {item.name} | {item.stage} | {item.rule} | {codes} |")
    return "\n".join(lines)


__all__ = [
    "PSTACK_PRINCIPLES",
    "Principle",
    "principle",
    "principles_for",
    "render_table",
    "unmapped_principles",
]
