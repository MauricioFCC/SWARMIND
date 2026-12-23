"""Tests del catalogo MCP frontera (ast-grep y repomix, spec 11.125)."""

from __future__ import annotations

from harness.tools_sandbox.mcp_catalog import (
    CATEGORIES,
    SKILL_TO_TOOLS,
    catalog_servers,
    servers_for_skill,
    servers_for_task,
)


def test_catalog_contiene_ast_grep_y_repomix() -> None:
    """Ambos servers existen en la SSOT."""
    names = catalog_servers()
    assert "ast-grep" in names
    assert "repomix" in names


def test_tarea_estructura_incluye_ast_grep() -> None:
    """Busqueda estructural mapea a ast-grep."""
    assert "ast-grep" in servers_for_task(
        "busca funciones con ast-grep de forma estructural"
    )


def test_tarea_empaquetar_incluye_repomix() -> None:
    """Empaquetar repo/codebase mapea a repomix."""
    assert "repomix" in servers_for_task(
        "empaqueta el codebase con repomix y cuenta tokens"
    )


def test_skill_comprehension_incluye_ambos() -> None:
    """codebase-comprehension aprovecha ast-grep y repomix."""
    tools = servers_for_skill("codebase-comprehension")
    assert "ast-grep" in tools
    assert "repomix" in tools
    assert set(tools) <= set(catalog_servers())


def test_categorias_y_skills_solo_usan_servers_reales() -> None:
    """CATEGORIES/SKILL_TO_TOOLS referencian nombres del catalogo."""
    known = set(catalog_servers())
    for servers in CATEGORIES.values():
        assert set(servers) <= known
    for servers in SKILL_TO_TOOLS.values():
        assert set(servers) <= known
