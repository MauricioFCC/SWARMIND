"""context_brief.py — Paquete de contexto acotado para ahorrar tokens.

WHAT: resume una spec y un diff en título, criterios de aceptación, diffstat por
archivo, riesgos y un extracto acotado a un presupuesto de caracteres.

WHY: leer spec+diff completos consume contexto; el agente suele necesitar solo
intención, criterios, archivos y riesgos. El presupuesto es explícito y el
truncado nunca es silencioso.

WHERE: `scripts/swarmind.py brief`; research
`docs/research/frontier-2026-12-09-cli-tokens.md`.

Coste: O(|spec| + |diff|) tiempo; O(max_chars) memoria.
"""

from __future__ import annotations

from dataclasses import dataclass

from harness.validation.blind_review import extract_acceptance_criteria

#: Presupuesto por defecto del render (caracteres).
DEFAULT_MAX_CHARS = 4_000

#: Presupuesto minimo (por debajo no cabe el esqueleto).
MIN_BUDGET = 200

#: Máximo de criterios incluidos.
MAX_CRITERIA = 12

#: Líneas de diff que ya se consideran "grande".
LARGE_DIFF_LINES = 200

#: Subcadenas de ruta consideradas sensibles.
SENSITIVE_PARTS = ("security", "auth", "secret", "migration", "crypto")

#: Marca de truncado explícito.
TRUNCATION_MARK = "[TRUNCADO: {n} caracteres omitidos]"


@dataclass(frozen=True)
class FileStat:
    """Cambios de un archivo en el diff.

    Args:
        path: Ruta del archivo.
        added: Líneas añadidas.
        removed: Líneas eliminadas.
    """

    path: str
    added: int
    removed: int


@dataclass(frozen=True)
class Brief:
    """Contexto acotado de una tarea.

    Args:
        title: Título de la spec.
        criteria: Criterios de aceptación (≤12).
        files: Diffstat por archivo.
        risks: Riesgos detectados.
        diff_excerpt: Extracto (posiblemente truncado).
        input_chars: Caracteres de entrada (spec + diff).
        output_chars: Caracteres del render.
        saved_pct: Ahorro porcentual (0..100).
        truncated: True si el extracto se recortó.
    """

    title: str
    criteria: tuple[str, ...]
    files: tuple[FileStat, ...]
    risks: tuple[str, ...]
    diff_excerpt: str
    input_chars: int
    output_chars: int
    saved_pct: float
    truncated: bool

    def to_dict(self) -> dict[str, object]:
        """Serializa el brief.

        Returns:
            Dict con listas (apto para JSON).
        """
        return {
            "title": self.title,
            "criteria": list(self.criteria),
            "files": [{"path": item.path, "added": item.added, "removed": item.removed} for item in self.files],
            "risks": list(self.risks),
            "truncated": self.truncated,
            "input_chars": self.input_chars,
            "output_chars": self.output_chars,
            "saved_pct": round(self.saved_pct, 1),
        }


def _title(spec_md: str) -> str:
    """Extrae el primer encabezado.

    Args:
        spec_md: Markdown de la spec.

    Returns:
        Título o ``"Spec sin titulo"``.
    """
    for line in spec_md.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip() or "Spec sin titulo"
    return "Spec sin titulo"


def _diffstat(diff: str) -> tuple[FileStat, ...]:
    """Calcula añadidos/eliminados por archivo.

    Args:
        diff: Diff unificado.

    Returns:
        Estadísticas en orden de aparición.
    """
    stats: dict[str, list[int]] = {}
    current: str | None = None
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:].strip()
            stats.setdefault(current, [0, 0])
            continue
        if current is None:
            continue
        if line.startswith("+") and not line.startswith("+++"):
            stats[current][0] += 1
        elif line.startswith("-") and not line.startswith("---"):
            stats[current][1] += 1
    return tuple(FileStat(path, added, removed) for path, (added, removed) in stats.items())


def _risks(files: tuple[FileStat, ...], diff: str) -> tuple[str, ...]:
    """Detecta riesgos deterministas.

    Args:
        files: Diffstat.
        diff: Diff completo.

    Returns:
        Riesgos en orden estable.
    """
    risks: list[str] = []
    paths = [item.path for item in files]
    if any("test" in path for path in paths):
        risks.append("tests tocados")
    if any(part in path.lower() for path in paths for part in SENSITIVE_PARTS):
        risks.append("ruta sensible")
    if len(diff.splitlines()) > LARGE_DIFF_LINES:
        risks.append("diff grande")
    return tuple(risks)


def _render(
    title: str,
    criteria: tuple[str, ...],
    files: tuple[FileStat, ...],
    risks: tuple[str, ...],
    excerpt: str,
    saved_slot: str,
) -> str:
    """Renderiza el brief con un hueco fijo para el ahorro.

    Args:
        title: Título.
        criteria: Criterios.
        files: Diffstat.
        risks: Riesgos.
        excerpt: Extracto de diff.
        saved_slot: Texto de ancho fijo para el ahorro.

    Returns:
        Markdown acotado.
    """
    lines = [f"# Brief — {title}", "", "## Criterios"]
    lines += [f"- {item}" for item in criteria] or ["- (ninguno)"]
    lines += ["", "## Archivos"]
    lines += [f"- {item.path} (+{item.added}/-{item.removed})" for item in files] or ["- (sin diff)"]
    lines += ["", "## Riesgos"]
    lines += [f"- {item}" for item in risks] or ["- ninguno"]
    lines += ["", "## Extracto", "```diff", excerpt.rstrip(), "```", ""]
    lines.append(f"ahorro: {saved_slot}")
    return "\n".join(lines)


def _prepare(spec_md: str, diff: str) -> tuple[str, tuple[str, ...], tuple[FileStat, ...], tuple[str, ...]]:
    """Extrae título, criterios, diffstat y riesgos.

    Args:
        spec_md: Markdown de la spec.
        diff: Diff unificado.

    Returns:
        ``(titulo, criterios, archivos, riesgos)``.
    """
    criteria = extract_acceptance_criteria(spec_md)[:MAX_CRITERIA]
    files = _diffstat(diff)
    return _title(spec_md), criteria, files, _risks(files, diff)


def _clip(diff: str, room: int) -> tuple[str, bool]:
    """Recorta el diff al espacio disponible con marca explícita.

    Args:
        diff: Diff completo.
        room: Caracteres disponibles.

    Returns:
        ``(extracto, truncado)``.
    """
    if len(diff) <= room:
        return diff, False
    excerpt = diff[: max(0, room)]
    cut = excerpt.rfind("\n")
    excerpt = excerpt[: cut if cut > 0 else len(excerpt)]
    omitted = len(diff) - len(excerpt)
    return excerpt + "\n" + TRUNCATION_MARK.format(n=omitted), True


def _with_savings(
    title: str,
    criteria: tuple[str, ...],
    files: tuple[FileStat, ...],
    risks: tuple[str, ...],
    excerpt: str,
    input_chars: int,
) -> tuple[str, float]:
    """Renderiza con el ahorro real y lo devuelve.

    Args:
        title: Título.
        criteria: Criterios.
        files: Diffstat.
        risks: Riesgos.
        excerpt: Extracto.
        input_chars: Caracteres de entrada.

    Returns:
        ``(markdown_final, saved_pct)``.
    """
    provisional = _render(title, criteria, files, risks, excerpt, "  0.0%")
    saved = 0.0 if input_chars == 0 else max(0.0, (1 - len(provisional) / input_chars) * 100)
    return _render(title, criteria, files, risks, excerpt, f"{saved:5.1f}%"), saved


def build_brief(spec_md: str, diff: str = "", *, max_chars: int = DEFAULT_MAX_CHARS) -> Brief:
    """Construye el contexto acotado.

    Args:
        spec_md: Spec.
        diff: Diff.
        max_chars: Presupuesto (>= MIN_BUDGET).
    Returns:
        Brief con ahorro.
    Raises:
        ValueError: Presupuesto invalido.
    """
    if max_chars < MIN_BUDGET:
        raise ValueError(f"WHAT: max_chars invalido ({max_chars}) | WHERE: build_brief")
    title, criteria, files, risks = _prepare(spec_md, diff)
    skeleton = _render(title, criteria, files, risks, "", "  0.0%")
    room = max_chars - len(skeleton) - len(TRUNCATION_MARK.format(n=999999))
    excerpt, truncated = _clip(diff, room)
    final, saved = _with_savings(title, criteria, files, risks, excerpt, len(spec_md) + len(diff))
    return Brief(
        title=title,
        criteria=criteria,
        files=files,
        risks=risks,
        diff_excerpt=excerpt,
        input_chars=len(spec_md) + len(diff),
        output_chars=len(final),
        saved_pct=saved,
        truncated=truncated,
    )


def render_brief(brief: Brief) -> str:
    """Renderiza el brief final.

    Args:
        brief: Brief construido.

    Returns:
        Markdown acotado.
    """
    return _render(
        brief.title,
        brief.criteria,
        brief.files,
        brief.risks,
        brief.diff_excerpt,
        f"{brief.saved_pct:5.1f}%",
    )


__all__ = [
    "DEFAULT_MAX_CHARS",
    "MIN_BUDGET",
    "Brief",
    "FileStat",
    "build_brief",
    "render_brief",
]
