"""Contrato de la imagen del repositorio (README, hubs e índices de docs).

WHAT: README corto y veraz, hub de documentación Diátaxis, índices de
agentes/skills generados desde la SSOT y gate de enlaces internos.

WHY: la fachada del repo había derivado (42/25/7000 vs 49/26/7745); un
visitante recibía información falsa y el mantenedor pagaba deuda manual.

WHERE: harness/tests — lectura de docs + ejecución de scripts del repo.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(1, str(ROOT / "scripts"))

import check_docs_links as links
import gen_docs_index as index


class TestLinks:
    """El checker resuelve relativos y rutas mdbook, e ignora código."""

    def test_relativo_roto_y_valido(self, tmp_path: Path) -> None:
        """Detecta el roto y acepta el que existe."""
        (tmp_path / "ok.md").write_text("ok", encoding="utf-8")
        doc = tmp_path / "doc.md"
        doc.write_text("[ok](ok.md)\n[mal](missing.md)\n", encoding="utf-8")
        broken = links.check_files([doc])
        assert [item.target for item in broken] == ["missing.md"]

    def test_ruta_raiz_mdbook(self, tmp_path: Path) -> None:
        """`/assets/x` se resuelve contra docs/src/<lang>/."""
        base = tmp_path / "docs" / "src" / "es"
        (base / "assets").mkdir(parents=True)
        (base / "assets" / "logo.svg").write_text("<svg/>", encoding="utf-8")
        doc = base / "README.md"
        doc.write_text("[logo](/assets/logo.svg)\n", encoding="utf-8")
        assert links.check_files([doc]) == []

    def test_ignora_bloques_de_codigo(self, tmp_path: Path) -> None:
        """Un enlace dentro de un fence no es un enlace real."""
        doc = tmp_path / "doc.md"
        doc.write_text("```\n[no](missing.md)\n```\n", encoding="utf-8")
        assert links.check_files([doc]) == []

    def test_fachada_sin_rotos(self) -> None:
        """README, hubs y SUMMARY no tienen enlaces internos rotos."""
        assert links.check_files(links.default_paths()) == []


class TestIndexes:
    """Los catálogos se generan desde la SSOT y detectan drift."""

    def test_conteos_reales(self) -> None:
        """El índice declara los agentes y skills reales (26/49)."""
        agents = index._agents()
        skills = index._skills()
        assert len(agents) == 26
        assert len(skills) == 50
        assert "50 skills" in index.render_skills(skills)
        assert "26 agentes" in index.render_agents(agents)

    def test_archivos_al_dia(self) -> None:
        """`--check` no encuentra drift en los índices versionados."""
        assert index._sync(write=False) == 0


class TestReadme:
    """El README es la primera impresión: corto, veraz y navegable."""

    def test_longitud_y_secciones(self) -> None:
        """<= 260 líneas y secciones esenciales + diagrama Mermaid."""
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        assert len(text.splitlines()) <= 260
        for section in ("## Quickstart", "## Architecture", "## Documentation",
                        "## Status and limitations"):
            assert section in text
        assert "```mermaid" in text

    def test_conteos_reales(self) -> None:
        """Declara 50 skills, 26 agentes y 8.8k tests; sin cifras viejas."""
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        assert "50 skills" in text
        assert "26 agents" in text
        assert "8.8k" in text
        for stale in ("42 skills", "25 agents", "7000+", "0 files over 500",
                      "7.7k", "49 skills", "LanceDB"):
            assert stale not in text


class TestDocsHub:
    """`docs/README.md` es el mapa Diátaxis y SUMMARY apunta a los índices."""

    def test_hub_diataxis(self) -> None:
        """Existen las cuatro categorías y enlaces a ES/EN y roadmap."""
        text = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
        for term in ("Tutorial", "How-to", "Reference", "Explanation"):
            assert term in text
        assert "docs/src/es/README.md" in text
        assert "docs/src/es/roadmap/estado.md" in text

    def test_estado_conciso_e_indices_historicos(self) -> None:
        """Roadmap vigente corto y archivos historicos/indexados presentes."""
        estado = (ROOT / "docs" / "src" / "es" / "roadmap" / "estado.md").read_text(
            encoding="utf-8"
        )
        assert len(estado.splitlines()) <= 150
        for rel in (
            "docs/src/es/roadmap/estado-historico.md",
            "docs/specs/README.md",
            "docs/research/README.md",
            "docs/src/es/reference/README.md",
        ):
            assert (ROOT / rel).is_file(), rel

    def test_summary_sin_catalogos_manuales(self) -> None:
        """SUMMARY no enumera 20 agentes/34 skills: usa los índices."""
        text = (ROOT / "docs" / "src" / "es" / "SUMMARY.md").read_text(encoding="utf-8")
        assert "(20)" not in text and "(34)" not in text
        assert "(49)" not in text
        assert "agents/INDEX.md" in text
        assert "skills/INDEX.md" in text
        assert "roadmap/estado.md" in text

    def test_hubs_y_guias_sin_claims_viejos(self) -> None:
        """Hubs, guía rápida, setup y guía de agentes usan 50/26, RuscaDB y v4.2.0."""
        paths = (
            "docs/README.md", "docs/src/es/README.md", "docs/src/en/README.md",
            "GUIA_SWARMIND.md", "SETUP.md",
            "docs/src/es/guide/agentes-y-skills.md",
        )
        for rel in paths:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for stale in ("LanceDB", "7.7k", "v4.1.0", "Python 3.10"):
                assert stale not in text, f"{stale!r} en {rel}"
        agentes = (ROOT / "docs/src/es/guide/agentes-y-skills.md").read_text(
            encoding="utf-8"
        )
        assert "50 skills" in agentes and "26 agentes" in agentes
        assert "v4.2.0" in agentes
