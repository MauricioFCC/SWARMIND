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
    LazySkillLoader,
    SkillInfo,
    create_loader,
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

class TestContextBuilding:
    """Tests para construcción de contexto activo."""

    def test_get_active_skills_context_empty(self) -> None:
        """get_active_skills_context sin skills activos retorna vacío."""
        loader = LazySkillLoader(auto_discover=False)
        ctx = loader.get_active_skills_context()
        assert ctx == ""

    def test_get_active_skills_context_with_skills(self, skills_dir: Path) -> None:
        """get_active_skills_context retorna contenido formateado."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier2(["hedgefund"])
        ctx = loader.get_active_skills_context()
        assert "## Loaded Skills" in ctx
        assert "hedgefund" in ctx
        assert "(minified)" in ctx

    def test_get_active_skills_context_tier3(self, skills_dir: Path) -> None:
        """Skills en tier 3 muestran '(full)'."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier3(["quant-trading"])
        ctx = loader.get_active_skills_context()
        assert "(full)" in ctx
        assert "quant-trading" in ctx

    def test_get_loaded_skill_names(self, skills_dir: Path) -> None:
        """get_loaded_skill_names retorna nombres de skills cargados."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier2(["hedgefund"])
        names = loader.get_loaded_skill_names()
        assert "hedgefund" in names
        assert "quant-trading" not in names

    def test_get_loaded_skill_names_filtered(self, skills_dir: Path) -> None:
        """get_loaded_skill_names filtra por tier (tier >= N)."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier3(["quant-trading"])
        names_t1 = loader.get_loaded_skill_names(tier=1)
        names_t3 = loader.get_loaded_skill_names(tier=3)
        names_t4 = loader.get_loaded_skill_names(tier=4)
        assert "quant-trading" in names_t3
        # tier >= 1 incluye todos los cargados
        assert "quant-trading" in names_t1
        # tier >= 4 no incluye nada (max tier es 3)
        assert "quant-trading" not in names_t4

class TestDomainDetection:
    """Tests para detect_domains."""

    def test_detect_general(self, skills_dir: Path) -> None:
        """Mensaje genérico retorna ['general']."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        domains = loader.detect_domains("configure the system please")
        assert "general" in domains

    def test_detect_trading(self, skills_dir: Path) -> None:
        """Mensaje con keywords de trading detecta dominio trading."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        domains = loader.detect_domains("implement a trading strategy with alpha signals")
        assert "trading" in domains

    def test_detect_empty_message(self, skills_dir: Path) -> None:
        """Mensaje vacío retorna ['general']."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        domains = loader.detect_domains("")
        assert domains == ["general"]

    def test_detect_general_always_present(self, skills_dir: Path) -> None:
        """'general' siempre está incluido al final."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        domains = loader.detect_domains("buy 100 shares of AAPL market order")
        assert domains[-1] == "general"

    def test_detect_ranking_by_score(self, skills_dir: Path) -> None:
        """Dominios se ordenan por score descendente."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        # healthtech tiene keywords que deberían puntuar
        domains = loader.detect_domains("patient diagnosis and clinical healthcare")
        # 'health' y 'clinical' y 'healthcare' deberían dar healthtech sobre general
        assert "healthtech" in domains

    def test_detect_caches_results(self, skills_dir: Path) -> None:
        """Resultados se cachean en _domain_cache.

        Solo se cachea si hay match de keywords (scores no vacío).
        """
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        # "configure system deploy" contiene keywords de 'general'
        loader.detect_domains("configure system deploy the api")
        assert len(loader._domain_cache) >= 1

class TestHitTracking:
    """Tests para record_hit y auto-promoción."""

    def test_record_hit_increments(self, skills_dir: Path) -> None:
        """record_hit incrementa hit_count y stats."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.record_hit("hedgefund")
        skill = loader._skills["hedgefund"]
        assert skill.hit_count == 1
        assert loader._stats["hits"] == 1

    def test_record_hit_unknown_skill(self, skills_dir: Path) -> None:
        """record_hit con skill desconocido no falla."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.record_hit("void")  # no error

    def test_auto_promote_after_3_hits(self, skills_dir: Path) -> None:
        """3 hits promueven automáticamente a tier 2."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        skill = loader._skills["hedgefund"]
        assert skill.tier == 1
        for _ in range(3):
            loader.record_hit("hedgefund")
        assert skill.tier >= 2
        assert skill.loaded is True

    def test_auto_promote_does_not_downgrade(self, skills_dir: Path) -> None:
        """Auto-promoción no baja tier si ya está en tier 3."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier3(["quant-trading"])
        skill = loader._skills["quant-trading"]
        assert skill.tier == 3
        for _ in range(5):
            loader.record_hit("quant-trading")
        assert skill.tier == 3  # no downgrade

class TestGetSkill:
    """Tests para get_skill."""

    def test_get_skill_exists(self, skills_dir: Path) -> None:
        """get_skill retorna SkillInfo si existe."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        skill = loader.get_skill("hedgefund")
        assert skill is not None
        assert skill.name == "hedgefund"

    def test_get_skill_nonexistent(self, skills_dir: Path) -> None:
        """get_skill retorna None si no existe."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        skill = loader.get_skill("void")
        assert skill is None

class TestStats:
    """Tests para get_stats."""

    def test_get_stats_initial(self) -> None:
        """get_stats inicial tiene valores en cero."""
        loader = LazySkillLoader(auto_discover=False)
        stats = loader.get_stats()
        assert stats["total_skills"] == 0
        assert stats["active_skills"] == 0
        assert stats["tokens_saved"] >= 0

    def test_get_stats_after_discovery(self, skills_dir: Path) -> None:
        """get_stats refleja skills descubiertos."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        stats = loader.get_stats()
        assert stats["total_skills"] == 4
        assert stats["tier1_only"] == 4
        assert stats["tier2_loaded"] == 0

    def test_get_stats_after_loading(self, skills_dir: Path) -> None:
        """get_stats refleja skills cargados."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier2(["hedgefund"])
        stats = loader.get_stats()
        assert stats["active_skills"] == 1
        assert stats["tier2_loaded"] == 1

    def test_get_stats_tokens_saved(self, skills_dir: Path) -> None:
        """get_stats calcula tokens ahorrados vs carga completa."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        stats = loader.get_stats()
        # Debe haber ahorro porque cargamos solo tier1
        assert stats["tokens_saved_pct"] >= 0

class TestExtractDescription:
    """Tests para _extract_description (YAML frontmatter)."""

    def test_extract_double_quotes(self) -> None:
        """Extrae description entre comillas dobles."""
        content = '---\ndescription: "My awesome skill"\n---\n\nContent'
        result = LazySkillLoader._extract_description(content)
        assert result == "My awesome skill"

    def test_extract_single_quotes(self) -> None:
        """Extrae description entre comillas simples."""
        content = "---\ndescription: 'Single quoted desc'\n---\n\nContent"
        result = LazySkillLoader._extract_description(content)
        assert result == "Single quoted desc"

    def test_extract_unquoted(self) -> None:
        """Extrae description sin comillas."""
        content = "---\ndescription: Plain description here\n---\n\nContent"
        result = LazySkillLoader._extract_description(content)
        assert result == "Plain description here"

    def test_extract_no_description(self) -> None:
        """Sin description retorna string vacío."""
        content = "---\ntitle: My Skill\n---\n\nContent"
        result = LazySkillLoader._extract_description(content)
        assert result == ""

    def test_extract_empty_content(self) -> None:
        """Contenido vacío retorna string vacío."""
        result = LazySkillLoader._extract_description("")
        assert result == ""

    def test_extract_multiline_description(self) -> None:
        """Toma primera línea de description."""
        content = "---\ndescription: First line\nsecond line\n---\n\nContent"
        result = LazySkillLoader._extract_description(content)
        assert result == "First line"

class TestErrorHandling:
    """Tests para manejo de errores y edge cases."""

    def test_skills_dir_is_file_raises_error(self, tmp_path: Path) -> None:
        """Si skills_dir es un archivo, discover_skills lanza NotADirectoryError."""
        file_path = tmp_path / "notadir"
        file_path.write_text("", encoding="utf-8")
        with pytest.raises((NotADirectoryError, OSError)):
            LazySkillLoader(skills_dir=str(file_path), auto_discover=True)

    def test_skills_dir_with_subdirs_no_skill_files(self, tmp_path: Path) -> None:
        """Subdirectorios sin SKILL.md no rompen el descubrimiento."""
        sub = tmp_path / "subskill"
        sub.mkdir()
        # no SKILL.md dentro
        loader = LazySkillLoader(skills_dir=str(tmp_path), auto_discover=True)
        assert len(loader._skills) == 1  # subskill se descubre pero sin contenido
        skill = loader._skills["subskill"]
        assert skill.description == "Skill: subskill"

    def test_skill_file_with_bad_encoding_raises(self, tmp_path: Path) -> None:
        """Archivo con encoding inválido lanza UnicodeDecodeError."""
        sub = tmp_path / "badskill"
        sub.mkdir()
        (sub / "SKILL.md").write_bytes(b"---\ndescription: \xff\xfe bad\n---\n\ncontent")
        with pytest.raises(UnicodeDecodeError):
            LazySkillLoader(skills_dir=str(tmp_path), auto_discover=True)

    def test_load_tier2_skill_uses_full_fallback(self, mixed_skills_dir: Path) -> None:
        """load_tier2 para skill sin min.md usa content_tier3 como tier2 (fallback discover)."""
        loader = LazySkillLoader(skills_dir=str(mixed_skills_dir), auto_discover=True)
        # risk-execution solo tiene SKILL.md (content_tier3), sin min.md
        # Pero discover copia content_tier3 a content_tier2 como fallback
        result = loader.load_tier2(["risk-execution"])
        assert result["risk-execution"] is True
        skill = loader._skills["risk-execution"]
        # content_tier2 se pobló con fallback en discover -> tier 2
        assert skill.tier == 2

    def test_record_hit_before_discovery(self) -> None:
        """record_hit en loader vacío no falla."""
        loader = LazySkillLoader(auto_discover=False)
        loader.record_hit("anything")  # no error

    def test_dual_discovery_idempotent(self, skills_dir: Path) -> None:
        """Segundo discover_skills no duplica skills."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        count1 = len(loader._skills)
        loader.discover_skills()
        assert len(loader._skills) == count1

class TestSkillCache:
    """Tests para cache de skills — idempotencia y recarga."""

    def test_skill_cache_same_instance(self, skills_dir: Path) -> None:
        """Mismo objeto SkillInfo se reusa entre tier1 y tier2."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        skill_before = loader._skills["hedgefund"]
        loader.load_tier2(["hedgefund"])
        skill_after = loader._skills["hedgefund"]
        assert skill_before is skill_after
        assert skill_after.tier == 2

    def test_active_skills_distinct_from_all(self, skills_dir: Path) -> None:
        """_active_skills es un subconjunto de _skills."""
        loader = LazySkillLoader(skills_dir=str(skills_dir), auto_discover=True)
        loader.load_tier2(["hedgefund"])
        for name in loader._active_skills:
            assert name in loader._skills

    def test_cache_clear_on_different_instance(self) -> None:
        """Diferentes instancias tienen caches independientes."""
        loader1 = LazySkillLoader(auto_discover=False)
        loader2 = LazySkillLoader(auto_discover=False)
        loader1._skills["test"] = SkillInfo(name="test", description="d")
        assert "test" not in loader2._skills

class TestCreateLoader:
    """Tests para create_loader factory."""

    def test_create_loader_returns_instance(self) -> None:
        """create_loader retorna LazySkillLoader."""
        loader = create_loader()
        assert isinstance(loader, LazySkillLoader)

    def test_create_loader_auto_discovers(self, skills_dir: Path) -> None:
        """create_loader auto-descubre skills."""
        loader = create_loader(skills_dir=str(skills_dir))
        assert len(loader._skills) > 0
