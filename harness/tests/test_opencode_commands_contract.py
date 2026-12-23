"""Contrato de comandos personalizados OpenCode (AC-CMD1..4, AC-GO1, AC-DOC1)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
COMMANDS = ROOT / ".opencode" / "commands"
AGENTS = ROOT / ".opencode" / "agents"
REQUIRED = (
    "dispatch", "frontera", "map", "memoria", "mcp", "patch-free", "re", "run", "ver",
)
ALLOWED_KEYS = frozenset({"description", "agent", "model", "subagent", "subtask"})
PHASE_MARKERS = ("Load", "Research", "Design", "Spec", "TDD", "Docs")
PATH_RE = re.compile(r"(?<![\w./-])((?:scripts|harness|docs|\.opencode)/[A-Za-z0-9_./-]+)")
PLACEHOLDER_RE = re.compile(r"\$[A-Za-z_][A-Za-z0-9_]*")
MAX_CMD_CHARS = 1600
MAX_DESC_CHARS = 120


def _command_files() -> list[Path]:
    """Devuelve los comandos .md ordenados por nombre."""
    return sorted(COMMANDS.glob("*.md"))


def _split(path: Path) -> tuple[dict[str, object], str, str]:
    """Separa frontmatter YAML, cuerpo y texto crudo de un comando."""
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---"), f"{path.name} sin frontmatter"
    parts = text.split("---", 2)
    fm = yaml.safe_load(parts[1]) or {}
    assert isinstance(fm, dict), f"{path.name} frontmatter no es dict"
    return fm, parts[2], text


def _base_agents() -> set[str]:
    """Nombres de agentes base (excluye variantes .agent.min.md)."""
    return {
        path.stem for path in AGENTS.glob("*.md")
        if not path.name.endswith(".agent.min.md")
    }


def _command_names() -> list[str]:
    """Nombres (stem) de los comandos presentes."""
    return [path.stem for path in _command_files()]


def _referenced_paths(text: str) -> list[str]:
    """Extrae paths de repo referenciados, ignorando patrones incompletos."""
    tokens = PATH_RE.findall(text)
    return sorted({
        tok.rstrip(".,;:)`")
        for tok in tokens
        if not tok.endswith(("_", "-", "<"))
    })


def _expect_snippets() -> dict[str, tuple[str, ...]]:
    """Snippets obligatorios por comando (interconexiones clave)."""
    return {
        "memoria": ("knowledge_catalog.py", "search", "feedback", "gaps",
                    "useful|stale|missing", "Memory_Proyects"),
        "patch-free": ("beam-patcher", "micro-edits"),
        "mcp": ("mcp.timeout", "90000", "mcp_catalog"),
        "frontera": ("frontier-engineering", "plan.py", "knowledge_catalog.py",
                     "publish.py", "docs/research/frontier-"),
        "dispatch": ("plan.py", "feature_check.py", "SKILL_TO_AGENT"),
        "ver": ("feature_check.py", "validate_skills.py"),
        "re": ("reverse_engineering", "triage", "skill"),
        "run": ("swarmind.py run", "--json", "exit"),
        "map": ("swarmind.py map", "--budget", "RepoMap"),
    }


@pytest.fixture(scope="module")
def commands() -> dict[str, tuple[Path, dict[str, object], str, str]]:
    """Mapa nombre -> (path, frontmatter, cuerpo, texto crudo)."""
    result = {}
    for path in _command_files():
        fm, body, raw = _split(path)
        result[path.stem] = (path, fm, body, raw)
    return result


class TestMetadataComandos:
    """AC-CMD1: archivos, frontmatter, descripcion y agente."""

    def test_comandos_requeridos_existen(self) -> None:
        """Los 7 comandos canonicos existen."""
        names = set(_command_names())
        missing = sorted(set(REQUIRED) - names)
        assert missing == [], f"faltan comandos: {missing}"

    def test_frontmatter_solo_campos_oficiales(self, commands) -> None:
        """Solo se usan campos documentados por OpenCode."""
        bad = {}
        for name, (_p, fm, _b, _r) in commands.items():
            unknown = sorted(set(fm) - ALLOWED_KEYS)
            if unknown:
                bad[name] = unknown
        assert bad == {}, f"campos no oficiales: {bad}"

    def test_descripcion_clara_y_corta(self, commands) -> None:
        """CLR: description no vacia y <=120 chars."""
        bad = []
        for name, (_p, fm, _b, _r) in commands.items():
            desc = fm.get("description")
            if not isinstance(desc, str) or not desc.strip():
                bad.append((name, "vacia"))
            elif len(desc) > MAX_DESC_CHARS:
                bad.append((name, len(desc)))
        assert bad == [], f"descripciones invalidas: {bad}"

    def test_agent_referenciado_existe(self, commands) -> None:
        """Si hay agent en frontmatter, debe existir como agente base."""
        agents = _base_agents()
        bad = {
            name: fm.get("agent")
            for name, (_p, fm, _b, _r) in commands.items()
            if fm.get("agent") and fm.get("agent") not in agents
        }
        assert bad == {}, f"agentes inexistentes: {bad}"

    def test_modelo_con_formato_provider_modelo(self, commands) -> None:
        """Si hay model, cumple provider/model[#variant]."""
        pattern = re.compile(r"^[\w.-]+/[\w.-]+(?:#[\w.-]+)?$")
        bad = {
            name: fm.get("model")
            for name, (_p, fm, _b, _r) in commands.items()
            if fm.get("model") and not pattern.match(str(fm["model"]))
        }
        assert bad == {}, f"model invalido: {bad}"


class TestCuerpoComandos:
    """AC-CMD2/AC-CMD3/AC-CMD4: argumentos, paths, tamano y detalles."""

    def test_todos_usan_arguments(self, commands) -> None:
        """Cada comando declara al menos un $ARGUMENTS."""
        bad = {
            name: body.count("$ARGUMENTS")
            for name, (_p, _fm, body, _r) in commands.items()
            if body.count("$ARGUMENTS") < 1
        }
        assert bad == {}, f"comandos sin $ARGUMENTS: {bad}"

    def test_sin_placeholders_no_soportados(self, commands) -> None:
        """Solo $ARGUMENTS es placeholder valido (no $MODEL ni otros)."""
        bad = {}
        for name, (_p, _fm, body, raw) in commands.items():
            found = set(PLACEHOLDER_RE.findall(raw)) - {"$ARGUMENTS"}
            if found:
                bad[name] = sorted(found)
        assert bad == {}, f"placeholders no soportados: {bad}"

    def test_cuerpo_terso(self, commands) -> None:
        """Cada comando <=1600 chars (progressive disclosure)."""
        bad = {
            name: len(raw)
            for name, (_p, _fm, _b, raw) in commands.items()
            if len(raw) > MAX_CMD_CHARS
        }
        assert bad == {}, f"comandos demasiado largos: {bad}"

    def test_paths_referenciados_existen(self, commands) -> None:
        """Todo path explicito de repo existe."""
        missing = {}
        for name, (_p, _fm, body, raw) in commands.items():
            missing[name] = [
                tok for tok in _referenced_paths(raw) if not (ROOT / tok).exists()
            ]
        missing = {k: v for k, v in missing.items() if v}
        assert missing == {}, f"paths inexistentes: {missing}"

    @pytest.mark.parametrize("name", REQUIRED)
    def test_snippets_por_comando(self, commands, name: str) -> None:
        """Cada comando cita sus interconexiones clave."""
        _path, _fm, body, _raw = commands[name]
        missing = [s for s in _expect_snippets()[name] if s not in body]
        assert missing == [], f"/{name} sin snippets: {missing}"

    def test_patch_free_sin_model_placeholder(self, commands) -> None:
        """patch-free no usa $MODEL (OpenCode no lo sustituye)."""
        _p, _fm, _body, raw = commands["patch-free"]
        assert "$MODEL" not in raw

    def test_mcp_usa_timeout_v2(self, commands) -> None:
        """mcp.md cita mcp.timeout V2, no experimental.mcp_timeout V1."""
        _p, _fm, body, _raw = commands["mcp"]
        assert "mcp.timeout" in body
        assert "90000" in body
        assert "experimental.mcp_timeout" not in body

    def test_frontera_conserva_fases_y_memoria(self, commands) -> None:
        """frontera mantiene 6 fases, memoria y publish."""
        _p, _fm, body, raw = commands["frontera"]
        for marker in PHASE_MARKERS:
            assert marker in body
        assert "knowledge_catalog.py" in body
        assert len(raw) <= 1200


class TestPrincipiosGoAplicados:
    """AC-GO1: CLR/ORT/STD/AUT sobre el catalogo de comandos."""

    def test_ortogonalidad_descripciones_y_cuerpos(self, commands) -> None:
        """ORT: una responsabilidad por comando, sin plantillas duplicadas."""
        descs = [str(fm.get("description", "")).strip() for _p, fm, _b, _r in commands.values()]
        bodies = [body.strip() for _p, _fm, body, _r in commands.values()]
        assert len(set(descs)) == len(descs), "descripciones duplicadas"
        assert len(set(bodies)) == len(bodies), "cuerpos duplicados"

    def test_std_sin_dependencias_externas(self, commands) -> None:
        """STD: solo /mcp menciona npx como guia; resto sin instalar deps."""
        for name, (_p, _fm, body, _raw) in commands.items():
            if name == "mcp":
                continue
            assert "npx " not in body, f"/{name} no debe requerir npx"
            assert "pip install" not in body, f"/{name} no debe requerir pip"

    def test_aut_sin_red_en_plantillas(self, commands) -> None:
        """AUT: plantillas deterministas sin URLs que dependan de red."""
        bad = [
            name for name, (_p, _fm, body, _r) in commands.items()
            if "http://" in body or "https://" in body
        ]
        assert bad == [], f"comandos con URL: {bad}"


class TestDocumentacionOpenCode:
    """AC-DOC1: README y guias alineados con la realidad medida."""

    def test_readme_opencode_actualizado(self) -> None:
        """README de .opencode declara 26 agentes, 50 skills, RuscaDB y 7 comandos."""
        text = (ROOT / ".opencode" / "README.md").read_text(encoding="utf-8")
        for token in ("26 agentes", "50 skills", "RuscaDB"):
            assert token in text, f"falta {token!r} en .opencode/README.md"
        for name in REQUIRED:
            assert f"/{name}" in text, f"falta /{name} en .opencode/README.md"
        for legacy in ("5 agentes", "10 skills", "394 tests", "LanceDB"):
            assert legacy not in text, f"claim legacy {legacy!r} en .opencode/README.md"

    def test_guias_actualizadas(self) -> None:
        """Guias usan counts reales y documentan comandos slash."""
        como = (ROOT / "docs/src/es/guide/como-usar.md").read_text(encoding="utf-8")
        agentes = (ROOT / "docs/src/es/guide/agentes-y-skills.md").read_text(encoding="utf-8")
        assert "50 skills" in como
        for name in REQUIRED:
            assert f"/{name}" in como, f"falta /{name} en como-usar.md"
        for legacy in ("35 skills", "22 agentes"):
            assert legacy not in agentes, f"claim legacy {legacy!r} en agentes-y-skills.md"
        for token in ("50 skills", "26 agentes", "v4.2.0"):
            assert token in agentes, f"falta {token!r} en agentes-y-skills.md"

    def test_specs_actualizadas(self) -> None:
        """Specs de frontera/recursion reflejan estado real."""
        frontier = (ROOT / "docs/specs/frontier-cycle.md").read_text(encoding="utf-8")
        recursion = (ROOT / "docs/specs/recursive-harness-optimization.md").read_text(
            encoding="utf-8"
        )
        assert "fail_under = 80" in frontier
        assert "50 skills" in frontier
        assert "parcial" in recursion.lower()
        assert "PBT" in recursion
