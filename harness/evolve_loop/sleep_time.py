"""sleep_time.py — consolidación offline de memoria estilo ACE (SP-11).

WHAT: job determinista de "sleep-time": deduplica recuerdos por similitud
Jaccard, descarta los de baja utilidad o antigüedad excesiva y recorta al
presupuesto de entradas/caracteres generando un bloque de playbook compacto.

WHY: Agentic Context Engineering (arXiv:2510.04618) separa la curación del
contexto del turno activo; consolidar fuera de línea evita inflar el prompt
y retirar recuerdos obsoletos.

WHERE: complementa ``harness.evolve_loop.reflection_memory``; spec
``docs/specs/harness-evidence-suite.md``. No llama a LLM (puro offline).

Complejidad: dedupe O(n²) sobre tokens acotados; resto O(n log n).
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

#: Tokenizador simple de palabras alfanuméricas.
_TOKEN_RE = re.compile(r"[a-z0-9]+")


@dataclass(frozen=True)
class MemoryEntry:
    """Recuerdo candidato a consolidación.

    Args:
        entry_id: Identificador único.
        text: Contenido textual.
        utility: Utilidad observada (>=0).
        uses: Veces reutilizado (>=0).
        age_days: Antigüedad en días (>=0).
        tags: Etiquetas.
    """

    entry_id: str
    text: str
    utility: float = 0.0
    uses: int = 0
    age_days: float = 0.0
    tags: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Valida identidad, texto y métricas no negativas."""
        if not self.entry_id.strip() or not self.text.strip():
            raise ValueError("MemoryEntry requiere entry_id y text")
        if self.utility < 0 or self.uses < 0 or self.age_days < 0:
            raise ValueError("MemoryEntry no admite metricas negativas")


@dataclass(frozen=True)
class SleepPolicy:
    """Política de consolidación.

    Args:
        max_entries: Máximo de recuerdos conservados (>=1).
        min_utility: Utilidad mínima para conservar.
        max_age_days: Antigüedad máxima en días.
        max_chars: Presupuesto de caracteres del bloque conservado (>=1).
        dedupe_jaccard: Umbral de similitud para fusionar (0..1).
    """

    max_entries: int = 20
    min_utility: float = 0.05
    max_age_days: float = 90.0
    max_chars: int = 4000
    dedupe_jaccard: float = 0.8

    def __post_init__(self) -> None:
        """Valida la política."""
        if self.max_entries < 1 or self.max_chars < 1:
            raise ValueError("max_entries y max_chars deben ser >= 1")
        if not 0.0 <= self.dedupe_jaccard <= 1.0:
            raise ValueError("dedupe_jaccard debe estar en [0, 1]")


@dataclass(frozen=True)
class SleepReport:
    """Resultado de la consolidación.

    Args:
        kept: Recuerdos conservados (orden determinista).
        pruned: Recuerdos descartados o absorbidos.
        merged: Número de recuerdos absorbidos por dedupe.
        before_chars: Caracteres de entrada.
        after_chars: Caracteres conservados.
    """

    kept: tuple[MemoryEntry, ...]
    pruned: tuple[MemoryEntry, ...]
    merged: int
    before_chars: int
    after_chars: int

    @property
    def chars_saved(self) -> int:
        """Caracteres ahorrados.

        Returns:
            Diferencia before - after.
        """
        return self.before_chars - self.after_chars


#: Política por defecto.
DEFAULT_POLICY = SleepPolicy()


def _tokens(text: str) -> frozenset[str]:
    """Tokeniza a conjunto de palabras normalizadas.

    Args:
        text: Texto.

    Returns:
        Frozenset de tokens.
    """
    return frozenset(_TOKEN_RE.findall(text.lower()))


def _jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    """Similitud Jaccard entre dos conjuntos de tokens.

    Args:
        left: Conjunto A.
        right: Conjunto B.

    Returns:
        Similitud en [0, 1].
    """
    union = left | right
    if not union:
        return 1.0
    return len(left & right) / len(union)


def _merge(left: MemoryEntry, right: MemoryEntry) -> MemoryEntry:
    """Fusiona dos recuerdos duplicados de forma determinista.

    Conserva el texto del de mayor utilidad (desempate por id menor), suma
    usos, toma la utilidad máxima y la antigüedad mínima.

    Args:
        left: Recuerdo existente.
        right: Recuerdo nuevo.

    Returns:
        Recuerdo fusionado.
    """
    if (right.utility, right.entry_id) > (left.utility, left.entry_id):
        text, entry_id = right.text, min(left.entry_id, right.entry_id)
    else:
        text, entry_id = left.text, min(left.entry_id, right.entry_id)
    return MemoryEntry(
        entry_id=entry_id,
        text=text,
        utility=max(left.utility, right.utility),
        uses=left.uses + right.uses,
        age_days=min(left.age_days, right.age_days),
        tags=tuple(sorted(set(left.tags) | set(right.tags))),
    )


def dedupe_entries(entries: Sequence[MemoryEntry], threshold: float) -> tuple[list[MemoryEntry], int]:
    """Fusiona recuerdos con Jaccard >= umbral.

    Args:
        entries: Recuerdos de entrada.
        threshold: Umbral de similitud.

    Returns:
        ``(unicos, merged)`` con recuerdos fusionados.
    """
    kept: list[MemoryEntry] = []
    kept_tokens: list[frozenset[str]] = []
    merged = 0
    for entry in entries:
        tokens = _tokens(entry.text)
        match = next(
            (index for index, existing in enumerate(kept_tokens) if _jaccard(existing, tokens) >= threshold),
            None,
        )
        if match is None:
            kept.append(entry)
            kept_tokens.append(tokens)
            continue
        combined = _merge(kept[match], entry)
        kept[match] = combined
        kept_tokens[match] = _tokens(combined.text)
        merged += 1
    return kept, merged


def _prune(entries: Sequence[MemoryEntry], policy: SleepPolicy) -> tuple[list[MemoryEntry], list[MemoryEntry]]:
    """Separa conservados y descartados por utilidad/antigüedad.

    Args:
        entries: Recuerdos únicos.
        policy: Política.

    Returns:
        ``(vivos, descartados)``.
    """
    alive = [e for e in entries if e.utility >= policy.min_utility and e.age_days <= policy.max_age_days]
    dropped = [e for e in entries if e not in alive]
    return alive, dropped


def _fit_budget(entries: Sequence[MemoryEntry], policy: SleepPolicy) -> tuple[list[MemoryEntry], list[MemoryEntry]]:
    """Ordena por utilidad y recorta a max_entries/max_chars.

    Args:
        entries: Recuerdos vivos.
        policy: Política.

    Returns:
        ``(conservados, excedentes)``.
    """
    ranked = sorted(entries, key=lambda e: (-e.utility, -e.uses, e.entry_id))
    kept: list[MemoryEntry] = []
    overflow: list[MemoryEntry] = []
    used = 0
    for entry in ranked:
        size = len(entry.text) + 1
        if len(kept) < policy.max_entries and used + size <= policy.max_chars:
            kept.append(entry)
            used += size
        else:
            overflow.append(entry)
    return kept, overflow


def consolidate(entries: Sequence[MemoryEntry], policy: SleepPolicy = DEFAULT_POLICY) -> SleepReport:
    """Ejecuta el ciclo de consolidación offline.

    Args:
        entries: Recuerdos candidatos.
        policy: Política de consolidación.

    Returns:
        ``SleepReport`` con conservados, descartados y ahorro.

    Raises:
        ValueError: Si hay ``entry_id`` duplicados.
    """
    ids = [entry.entry_id for entry in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("entry_id duplicado en consolidate")
    before = sum(len(entry.text) for entry in entries)
    unique, merged = dedupe_entries(entries, policy.dedupe_jaccard)
    alive, dropped = _prune(unique, policy)
    kept, overflow = _fit_budget(alive, policy)
    pruned = sorted((*dropped, *overflow), key=lambda e: e.entry_id)
    after = sum(len(entry.text) for entry in kept)
    return SleepReport(tuple(kept), tuple(pruned), merged, before, after)


def playbook_block(report: SleepReport, *, max_chars: int = 2000) -> str:
    """Renderiza los recuerdos conservados como bloque compacto.

    Args:
        report: Reporte de consolidación.
        max_chars: Límite duro de caracteres (>=20).

    Returns:
        Texto de longitud ``<= max_chars``.

    Raises:
        ValueError: Si ``max_chars < 20``.
    """
    if max_chars < 20:
        raise ValueError("max_chars debe ser >= 20")
    lines = [f"- [{entry.entry_id}] {entry.text}" for entry in report.kept]
    rendered = "\n".join(lines)
    if len(rendered) <= max_chars:
        return rendered
    return rendered[: max_chars - 3] + "..."


__all__ = [
    "DEFAULT_POLICY",
    "MemoryEntry",
    "SleepPolicy",
    "SleepReport",
    "consolidate",
    "dedupe_entries",
    "playbook_block",
]
