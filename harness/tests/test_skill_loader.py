"""
Tests para LazySkillLoader — Carga progresiva de skills en 3 niveles.

Cubre: descubrimiento, cache, carga tier 1/2/3, detección de dominio,
minificación, manejo de errores y edge cases.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from harness.memory_rag.skill_loader import (
    DOMAIN_KEYWORDS,
    SKILL_DOMAIN_MAP,
    LazySkillLoader,
    SkillInfo,
)


def _make_skill_dir(
    base: Path,
    name: str,
    description: str = "Test skill description",
    full_content: str = "",
    min_content: str = "",
    has_full: bool = True,
    has_min: bool = True,
) -> Path:
    """Crea un directorio de skill con SKILL.md y/o SKILL.min.md."""
    skill_dir = base / name
    skill_dir.mkdir(exist_ok=True)
    frontmatter = f'---\ndescription: "{description}"\n---\n\n'

    if has_full:
        content = frontmatter + (full_content or f"# {name}\n\nFull content of {name}.")
        (skill_dir / "SKILL.md").write_text(content, encoding="utf-8")

    if has_min:
        content = frontmatter + (min_content or f"# {name} (minified)\n\nKey points of {name}.")
        (skill_dir / "SKILL.min.md").write_text(content, encoding="utf-8")

    return skill_dir

@pytest.fixture
def skills_dir() -> Path:
    """Directorio temporal con skills de prueba."""
    tmp = Path(tempfile.mkdtemp(prefix="skills_test_"))
    _make_skill_dir(tmp, "hedgefund", "Hedge fund institutional doctrine", has_full=True, has_min=True)
    _make_skill_dir(tmp, "quant-trading", "Quantitative trading strategies", has_full=True, has_min=True)
    _make_skill_dir(tmp, "alpha-research", "Alpha research and analysis", has_full=True, has_min=True)
    _make_skill_dir(tmp, "evolve", "Meta-skill for continuous improvement", has_full=True, has_min=False)
    yield tmp
    # Cleanup
    import shutil
    shutil.rmtree(str(tmp), ignore_errors=True)

@pytest.fixture
def empty_skills_dir() -> Path:
    """Directorio temporal vacío."""
    tmp = Path(tempfile.mkdtemp(prefix="skills_empty_"))
    yield tmp
    import shutil
    shutil.rmtree(str(tmp), ignore_errors=True)

@pytest.fixture
def mixed_skills_dir() -> Path:
    """Directorio con skills que tienen solo un formato."""
    tmp = Path(tempfile.mkdtemp(prefix="skills_mixed_"))
    # Solo SKILL.md
    _make_skill_dir(tmp, "risk-execution", "Risk and execution management", has_full=True, has_min=False)
    # Solo SKILL.min.md
    _make_skill_dir(tmp, "healthtech", "Healthtech domain skills", has_full=False, has_min=True)
    # Ninguno
    skill_dir3 = tmp / "custom-skill"
    skill_dir3.mkdir(exist_ok=True)
    yield tmp
    import shutil
    shutil.rmtree(str(tmp), ignore_errors=True)

class TestSkillInfo:
    """Tests para SkillInfo dataclass."""

    def test_to_tier1(self) -> None:
        """to_tier1 retorna name + description acotado."""
        info = SkillInfo(name="test", description="A " * 150)  # >200 chars
        t1 = info.to_tier1()
        assert info.name in t1
        assert info.description[:200] in t1
        assert len(t1) < 250

    def test_to_tier2_uses_tier2_content(self) -> None:
        """to_tier2 prefiere content_tier2 sobre content_tier3."""
        info = SkillInfo(
            name="test", description="desc",
            content_tier2="minified", content_tier3="full",
        )
        assert info.to_tier2() == "minified"

    def test_to_tier2_fallback_to_tier3(self) -> None:
        """to_tier2 cae a content_tier3 si no hay tier2."""
        info = SkillInfo(
            name="test", description="desc",
            content_tier2="", content_tier3="full only",
        )
        assert info.to_tier2() == "full only"

    def test_to_tier3(self) -> None:
        """to_tier3 retorna content_tier3."""
        info = SkillInfo(name="test", description="desc", content_tier3="full content")
        assert info.to_tier3() == "full content"

    def test_default_tier_is_1(self) -> None:
        """SkillInfo default tier es 1."""
        info = SkillInfo(name="test", description="desc")
        assert info.tier == 1

class TestDiscovery:
    """Tests para descubrimiento de skills."""

    def test_discover_skills(self, skills_dir: Path) -> None:
        """descubre skills del directorio."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        assert len(loader._skills) == 4
        assert "hedgefund" in loader._skills
        assert "evolve" in loader._skills

    def test_discover_no_auto_discover(self, skills_dir: Path) -> None:
        """auto_discover=False no descubre skills."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=False)
        assert len(loader._skills) == 0

    def test_discover_nonexistent_dir(self) -> None:
        """Directorio inexistente no causa error."""
        loader = LazySkillLoader(skills_dir="/nonexistent/path", auto_discover=True)
        assert len(loader._skills) == 0

    def test_discover_empty_dir(self, empty_skills_dir: Path) -> None:
        """Directorio vacío descubre 0 skills."""
        loader = LazySkillLoader(skills_dir=str(empty_skills_dir), auto_discover=True)
        assert len(loader._skills) == 0

    def test_discover_mixed_formats(self, mixed_skills_dir: Path) -> None:
        """Descubre skills con diferentes formatos de archivo."""
        loader = LazySkillLoader(skills_dir=str(mixed_skills_dir), auto_discover=True)
        assert "risk-execution" in loader._skills
        assert "healthtech" in loader._skills
        assert "custom-skill" in loader._skills
        # custom-skill no tiene archivos -> description por defecto
        custom = loader._skills["custom-skill"]
        assert custom.description == "Skill: custom-skill"

    def test_discover_reads_content(self, skills_dir: Path) -> None:
        """Descubre y cachea contenido de tiers."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        hedge = loader._skills["hedgefund"]
        assert hedge.content_tier2 != ""  # minified
        assert hedge.content_tier3 != ""  # full

    def test_discover_evolve_no_min(self, skills_dir: Path) -> None:
        """Skill sin min.md usa full como tier2."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        evolve = loader._skills["evolve"]
        assert evolve.content_tier2 == evolve.content_tier3
        assert evolve.content_tier3 != ""

class TestDomainMapping:
    """Tests para mapeo de skills a dominios."""

    def test_skill_domain_map_exists(self) -> None:
        """SKILL_DOMAIN_MAP contiene las skills esperadas."""
        assert "hedgefund" in SKILL_DOMAIN_MAP
        assert "quant-trading" in SKILL_DOMAIN_MAP
        assert "evolve" in SKILL_DOMAIN_MAP

    def test_unknown_skill_maps_to_general(self, skills_dir: Path) -> None:
        """Skill no mapeada obtiene dominio ['general']."""
        _make_skill_dir(skills_dir, "unknown-skill", "Some skill")
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        skill = loader._skills.get("unknown-skill")
        assert skill is not None
        assert skill.domain == ["general"]

    def test_domain_keywords(self) -> None:
        """DOMAIN_KEYWORDS contiene los dominios esperados."""
        assert "trading" in DOMAIN_KEYWORDS
        assert "general" in DOMAIN_KEYWORDS
        assert "quant" in DOMAIN_KEYWORDS["trading"]
        assert "health" in DOMAIN_KEYWORDS["healthtech"]

class TestTier1:
    """Tests para Tier 1: nombres + descripciones siempre en prompt."""

    def test_get_tier1_prompt_all(self, skills_dir: Path) -> None:
        """get_tier1_prompt lista todos los skills sin filtro."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        prompt = loader.get_tier1_prompt()
        assert "## Available Skills" in prompt
        assert "hedgefund" in prompt
        assert "quant-trading" in prompt
        assert "evolve" in prompt

    def test_get_tier1_prompt_domain_filter(self, skills_dir: Path) -> None:
        """get_tier1_prompt con domain_filter solo incluye skills de ese dominio."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        prompt = loader.get_tier1_prompt(domain_filter=["trading"])
        assert "quant-trading" in prompt
        # hedgefund es "general" -> no debería estar en filtro trading
        # (pero habilidades sin domain_filter solo se filtran por dominio)
        assert "hedgefund" not in prompt

    def test_get_tier1_prompt_empty_filter(self, skills_dir: Path) -> None:
        """domain_filter=['nonexistent'] retorna solo header."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        prompt = loader.get_tier1_prompt(domain_filter=["nonexistent"])
        assert "## Available Skills" in prompt
        assert "hedgefund" not in prompt

    def test_get_tier1_prompt_lazy_marker(self, skills_dir: Path) -> None:
        """Skills domain-triggered aparecen con [lazy] sin domain_filter."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        prompt = loader.get_tier1_prompt()  # sin filtro
        # quant-trading está en DOMAIN_TRIGGERED_SKILLS
        assert "[lazy]" in prompt

    def test_get_tier1_prompt_no_lazy_marker_with_filter(self, skills_dir: Path) -> None:
        """Con domain_filter, skills domain-triggered no muestran [lazy]."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        prompt = loader.get_tier1_prompt(domain_filter=["trading"])
        assert "[lazy]" not in prompt

    def test_get_tier1_prompt_empty_skills(self) -> None:
        """get_tier1_prompt sin skills solo muestra header."""
        loader = LazySkillLoader(auto_discover=False)
        prompt = loader.get_tier1_prompt()
        assert "## Available Skills" in prompt

class TestTier2:
    """Tests para Tier 2: carga on-demand de minified content."""

    def test_load_tier2_success(self, skills_dir: Path) -> None:
        """load_tier2 carga skill a tier 2."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results = loader.load_tier2(["hedgefund"])
        assert results["hedgefund"] is True
        skill = loader._skills["hedgefund"]
        assert skill.tier == 2
        assert skill.loaded is True
        assert "hedgefund" in loader._active_skills

    def test_load_tier2_unknown_skill(self, skills_dir: Path) -> None:
        """load_tier2 con skill desconocido retorna False."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results = loader.load_tier2(["nonexistent"])
        assert results["nonexistent"] is False

    def test_load_tier2_already_loaded(self, skills_dir: Path) -> None:
        """load_tier2 en skill ya cargado no incrementa loads."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier2(["hedgefund"])
        loads_before = loader._stats["loads_tier2"]
        loader.load_tier2(["hedgefund"])
        assert loader._stats["loads_tier2"] == loads_before

    def test_load_tier2_force_reload(self, skills_dir: Path) -> None:
        """force=True recarga incluso si ya está cargado."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier2(["hedgefund"])
        loads_before = loader._stats["loads_tier2"]
        loader.load_tier2(["hedgefund"], force=True)
        assert loader._stats["loads_tier2"] > loads_before

    def test_load_tier2_no_min_content_uses_full_fallback(self, mixed_skills_dir: Path) -> None:
        """Skill sin min.md usa full content como tier 2 (fallback en discover)."""
        loader = LazySkillLoader(skills_dir=str(mixed_skills_dir), auto_discover=True)
        results = loader.load_tier2(["risk-execution"])  # solo SKILL.md
        assert results["risk-execution"] is True
        skill = loader._skills["risk-execution"]
        # Nota: discover copia full content a tier2 como fallback
        assert skill.tier == 2  # tier 2 porque content_tier2 se pobló con full

    def test_load_tier2_no_content_at_all(self, mixed_skills_dir: Path) -> None:
        """Skill sin contenido alguno retorna False.

        Nota: custom-skill existe como directorio, se descubre con
        description="Skill: custom-skill", pero no tiene content_tier2
        porque no hay SKILL.md ni SKILL.min.md.
        """
        loader = LazySkillLoader(skills_dir=str(mixed_skills_dir), auto_discover=True)
        # custom-skill no tiene SKILL.md ni SKILL.min.md
        custom = loader._skills.get("custom-skill")
        assert custom is not None, "custom-skill debería descubrirse aunque sin archivos"
        assert custom.content_tier2 == "", "no debería tener content_tier2"
        results = loader.load_tier2(["custom-skill"])
        assert results["custom-skill"] is False

class TestTier3:
    """Tests para Tier 3: carga completa de skill."""

    def test_load_tier3_success(self, skills_dir: Path) -> None:
        """load_tier3 carga skill a tier 3."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results = loader.load_tier3(["quant-trading"])
        assert results["quant-trading"] is True
        skill = loader._skills["quant-trading"]
        assert skill.tier == 3
        assert skill.loaded is True

    def test_load_tier3_unknown_skill(self, skills_dir: Path) -> None:
        """load_tier3 con skill desconocido retorna False."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results = loader.load_tier3(["void"])
        assert results["void"] is False

    def test_load_tier3_no_content(self, empty_skills_dir: Path) -> None:
        """load_tier3 sin contenido retorna False."""
        loader = LazySkillLoader(skills_dir=str(empty_skills_dir), auto_discover=True)
        # Descubrió 0 skills así que no hay nada que cargar
        results = loader.load_tier3(["anything"])
        assert results["anything"] is False

class TestLoadForDomain:
    """Tests para load_for_domain — carga contextual."""

    def test_load_for_domain_trading(self, skills_dir: Path) -> None:
        """load_for_domain trading carga skills de trading."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results = loader.load_for_domain(["trading"])
        # quant-trading, alpha-research están en DOMAIN_TRIGGERED_SKILLS y dominio trading
        # hedgefund y evolve son ALWAYS_LOAD_SKILLS y también se cargan
        assert "quant-trading" in results
        assert "hedgefund" in results
        assert "evolve" in results

    def test_load_for_domain_unknown(self, skills_dir: Path) -> None:
        """load_for_domain con dominio desconocido solo carga always-on."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results = loader.load_for_domain(["nonexistent"])
        # Siempre carga ALWAYS_LOAD_SKILLS
        assert "hedgefund" in results
        assert "evolve" in results
        # No debe cargar domain-triggered skills
        assert "quant-trading" not in results

    def test_load_for_domain_multiple(self, skills_dir: Path) -> None:
        """load_for_domain con múltiples dominios."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results = loader.load_for_domain(["trading", "general"])
        assert len(results) >= 3

    def test_load_for_domain_tier_param(self, skills_dir: Path) -> None:
        """load_for_domain respeta el parámetro tier."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        results_t2 = loader.load_for_domain(["trading"], tier=2)
        results_t3 = loader.load_for_domain(["general"], tier=3)
        # Ambos deben tener always-on
        assert "hedgefund" in results_t2
        assert "hedgefund" in results_t3

    def test_load_for_domain_idempotent(self, skills_dir: Path) -> None:
        """load_for_domain es idempotente (segunda llamada no duplica)."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_for_domain(["trading"])
        loads_before = loader._stats["loads_tier2"]
        loader.load_for_domain(["trading"])
        assert loader._stats["loads_tier2"] == loads_before
