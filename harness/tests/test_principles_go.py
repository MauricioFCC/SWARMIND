"""Tests de la adaptación Go → principios universales (spec principles-go-adaptation).

Contrato:
  - los 5 códigos delta (CLR, ORT, STD, AUT, LBM) existen en base y min con su
    palabra clave;
  - la taxonomía sigue siendo biyección exacta con el N1 (52 códigos);
  - la versión 4.2.0 es idéntica en base/min/full (anti-drift);
  - el presupuesto N1 se respeta (≤60 líneas, ≤4 500 caracteres);
  - la spec documenta el mapeo GO1..GO10 y los no-objetivos.

Mutantes esperados:
  - borrar la línea ``CLR:`` del N1 → ``test_codes_present_in_base_and_min`` cae;
  - duplicar un código en dos categorías → ``test_taxonomy_is_bijection`` cae;
  - desincronizar la versión → ``test_version_is_synced`` cae.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from harness.context.principles_guard import n1_codes, taxonomy_drift, taxonomy_map

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / ".opencode" / "core"
BASE = CORE / "base_principles.md"
MIN = CORE / "base_principles.min.md"
FULL = CORE / "base_principles_full.md"
SPEC = ROOT / "docs" / "specs" / "principles-go-adaptation.md"
RESEARCH = ROOT / "docs" / "research" / "frontier-2026-11-30-go-principles.md"

#: Códigos delta y la palabra clave que debe aparecer en su línea N1.
DELTA_CODES: dict[str, tuple[str, ...]] = {
    "CLR": ("claridad", "lector"),
    "ORT": ("ortogonalidad", "interfaces"),
    "STD": ("stdlib", "dependencia"),
    "AUT": ("mecanico", "deterministas"),
    "LBM": ("less can be more", "minima"),
}

EXPECTED_CODES = 52
EXPECTED_VERSION = "4.2.0"
N1_MAX_LINES = 60
N1_MAX_CHARS = 4_500

_FENCE_MD = "```md"
_FENCE = "```"
_VERSION_RE = re.compile(r"^version:\s*([0-9]+(?:\.[0-9]+)*)", re.MULTILINE)


def _text(path: Path) -> str:
    """Lee un archivo de principios en UTF-8.

    Args:
        path: Ruta del archivo.

    Returns:
        Contenido del archivo.
    """
    return path.read_text(encoding="utf-8")


def _n1_block(text: str) -> str:
    """Extrae el primer bloque N1 cercado.

    Args:
        text: Contenido de un archivo de principios.

    Returns:
        Cuerpo del bloque N1.

    Raises:
        AssertionError: Si no hay bloque cercado.
    """
    start = text.find(_FENCE_MD)
    assert start != -1, "Sin bloque N1 (```md)"
    start += len(_FENCE_MD)
    end = text.find(_FENCE, start)
    assert end != -1, "Bloque N1 sin cierre"
    return text[start:end]


def _n1_line(text: str, code: str) -> str:
    """Devuelve la línea N1 de un código (normalizada a minúsculas).

    Args:
        text: Contenido de un archivo de principios.
        code: Código buscado.

    Returns:
        Línea del código.

    Raises:
        AssertionError: Si el código no está.
    """
    for line in _n1_block(text).splitlines():
        if line.strip().startswith(f"{code}:"):
            return line.strip().lower()
    raise AssertionError(f"N1 sin linea para {code}")


def _version(text: str) -> str:
    """Extrae la versión del frontmatter.

    Args:
        text: Contenido del archivo.

    Returns:
        Versión como string.
    """
    match = _VERSION_RE.search(text)
    assert match is not None, "Frontmatter sin version"
    return match.group(1)


def _remove_n1_code(text: str, code: str) -> str:
    """Mutación: elimina la línea N1 de un código.

    Args:
        text: Contenido de principios.
        code: Código a borrar.

    Returns:
        Texto mutado.
    """
    prefix = f"{code}:"
    return "\n".join(
        line for line in text.splitlines() if not line.strip().startswith(prefix)
    )


@pytest.mark.parametrize("code", sorted(DELTA_CODES))
def test_codes_present_in_base_and_min(code: str) -> None:
    """AC-GO1: cada código delta existe en base y min con su palabra clave."""
    for path in (BASE, MIN):
        line = _n1_line(_text(path), code)
        for keyword in DELTA_CODES[code]:
            assert keyword in line, f"{path.name}: {code} sin {keyword!r}"


def test_n1_count_is_52() -> None:
    """AC-GO2: el N1 (base y min) tiene 52 códigos exactos y sin duplicados."""
    for path in (BASE, MIN):
        codes = n1_codes(_text(path))
        assert len(codes) == EXPECTED_CODES, f"{path.name}: {len(codes)} codigos"
        assert len(set(codes)) == EXPECTED_CODES, f"{path.name}: duplicados"


def test_taxonomy_is_bijection() -> None:
    """AC-GO2: la taxonomía mapea exactamente los 52 códigos (sin fantasmas)."""
    text = _text(BASE)
    missing, ghosts = taxonomy_drift(n1_codes(text), taxonomy_map(text))
    assert missing == [], f"codigos N1 sin categoria: {missing}"
    assert ghosts == [], f"codigos fantasma en taxonomia: {ghosts}"
    mapping = taxonomy_map(text)
    for code in DELTA_CODES:
        categories = [cat for cat, codes in mapping.items() if code in codes]
        assert len(categories) == 1, f"{code} en {categories}"


def test_version_is_synced() -> None:
    """AC-GO3: base, min y full declaran la misma versión 4.2.0."""
    for path in (BASE, MIN, FULL):
        assert _version(_text(path)) == EXPECTED_VERSION, path.name


def test_n1_budget() -> None:
    """AC-GO4: el N1 no excede 60 líneas ni 4 500 caracteres."""
    for path in (BASE, MIN):
        block = _n1_block(_text(path)).strip()
        lines = [line for line in block.splitlines() if line.strip()]
        assert len(lines) <= N1_MAX_LINES, f"{path.name}: {len(lines)} lineas"
        assert len(block) <= N1_MAX_CHARS, f"{path.name}: {len(block)} chars"


def test_spec_documents_go_mapping_and_non_goals() -> None:
    """AC-GO5: la spec traza GO1..GO10, los 5 códigos y los no-objetivos."""
    spec = _text(SPEC)
    for index in range(1, 11):
        assert f"GO{index}" in spec, f"spec sin GO{index}"
    for code in DELTA_CODES:
        assert code in spec
    lowered = spec.lower()
    assert "no aplicado" in lowered
    assert "goroutine" in lowered


def test_research_has_sources_and_hypotheses() -> None:
    """AC-GO5: el research cita fuentes verificadas y ≥3 hipótesis."""
    research = _text(RESEARCH)
    assert research.count("| H") >= 3
    assert "https://go-proverbs.github.io/" in research
    assert "https://go.dev/talks/2012/splash.article" in research


def test_mutation_removed_code_is_detected() -> None:
    """AC-GO6: borrar CLR del N1 rompe el contrato (poder discriminante)."""
    mutated = _remove_n1_code(_text(BASE), "CLR")
    assert "CLR" not in n1_codes(mutated)
    with pytest.raises(AssertionError):
        _n1_line(mutated, "CLR")


def test_mutation_duplicate_category_is_detected() -> None:
    """AC-GO6: un código en dos categorías rompe la biyección."""
    text = _text(BASE)
    tampered = text.replace(
        "| PRC | Proceso e investigacion |", "| PRC | Proceso e investigacion | CLR,"
    )
    missing, ghosts = taxonomy_drift(n1_codes(tampered), taxonomy_map(tampered))
    assert ghosts == [], "CLR ya existe en N1: el duplicado es de categoria"
    assert not missing, "el N1 mutado debe seguir completo"
    assert taxonomy_map(tampered)["PRC"] & {"CLR"}
    assert taxonomy_map(tampered)["ARC"] & {"CLR"}


@given(st.sampled_from(sorted(DELTA_CODES)))
def test_p1_n1_parser_is_idempotent(code: str) -> None:
    """P1: el parser N1 es puro (mismo texto → mismo conjunto)."""
    text = _text(BASE)
    assert n1_codes(text) == n1_codes(text)
    assert code in n1_codes(text)
