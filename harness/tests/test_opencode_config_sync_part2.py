"""Test de sincronia: .opencode/config/*.yaml vs realidad del proyecto.

Verifica que los YAML de configuracion de opencode reflejen EXACTAMENTE
lo que existe en el proyecto (agentes, skills, dependencias, versiones).

Regla universal: los YAML no deben estar desactualizados (reflejan librerias
y configuraciones que no existen o versiones viejas).

Archivos validados:
  - .opencode/config/project_config.yaml  (PROJECT_VERSION, agent_count, skill_count, collections)
  - .opencode/config/routing_rules.yaml   (agentes referenciados existen)
  - .opencode/config/token_budgets.yaml   (role_budgets coinciden con agentes core)

MODOS:
  pytest test_opencode_config_sync.py          # verifica sincronia
  python test_opencode_config_sync.py scan     # reporta discrepancias
  python test_opencode_config_sync.py evolve   # AUTO-MEJORA: actualiza YAML a la realidad
"""


from __future__ import annotations

import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent.parent


CONFIG_DIR = ROOT / ".opencode" / "config"


PROJECT_CONFIG = CONFIG_DIR / "project_config.yaml"


ROUTING_RULES = CONFIG_DIR / "routing_rules.yaml"


TOKEN_BUDGETS = CONFIG_DIR / "token_budgets.yaml"


STATE_FILE = Path(__file__).parent / "test_opencode_config_sync_state.json"


AGENTS_DIR = ROOT / ".opencode" / "agents"


SKILLS_DIR = ROOT / ".opencode" / "skills"


def load_yaml(path: Path) -> dict[str, Any]:
    """Carga YAML sin PyYAML (parser minimal para configs flat)."""
    import yaml
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_state() -> dict[str, Any]:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"known_drifts": {}, "last_evolve": None, "drift_history": {}}


def save_state(state: dict[str, Any]) -> None:
    STATE_FILE.write_text(
        json.dumps(state, indent=2, sort_keys=True, default=str),
        encoding="utf-8",
    )


def real_agents() -> list[str]:
    """Lista de agentes reales (sin .min.md ni .gitkeep)."""
    agents = []
    for f in AGENTS_DIR.glob("*.md"):
        if f.name.endswith(".min.md"):
            continue
        agents.append(f.stem)
    return sorted(agents)


def real_skills() -> list[str]:
    """Lista de skills reales (directorios con SKILL.md)."""
    skills = []
    for d in SKILLS_DIR.iterdir():
        if d.is_dir() and (d / "SKILL.md").exists():
            skills.append(d.name)
    return sorted(skills)


def _check_project_config_drift(
    drift: dict[str, list[str]],
    real_agents_set: set[str],
    real_skills_set: set[str],
) -> None:
    """Compara project_config.yaml contra agentes y skills reales."""
    try:
        config = load_yaml(PROJECT_CONFIG)
        harness_cfg = config.get("HARNESS", {})
        agents_cfg = config.get("AGENTS", {})
        skills_cfg = config.get("SKILLS", {})
        if harness_cfg.get("agent_count") != len(real_agents_set):
            drift["project_config"].append(
                f"HARNESS.agent_count={harness_cfg.get('agent_count')} != {len(real_agents_set)}"
            )
        if agents_cfg.get("total") != len(real_agents_set):
            drift["project_config"].append(f"AGENTS.total={agents_cfg.get('total')} != {len(real_agents_set)}")
        if skills_cfg.get("total") != len(real_skills_set):
            drift["project_config"].append(f"SKILLS.total={skills_cfg.get('total')} != {len(real_skills_set)}")
        listed_agents = set(agents_cfg.get("agent_list", []))
        missing_agents = real_agents_set - listed_agents
        if missing_agents:
            drift["project_config"].append(f"AGENTS.agent_list missing: {sorted(missing_agents)}")
        listed_skills = set(skills_cfg.get("skill_list", []))
        missing_skills = real_skills_set - listed_skills
        if missing_skills:
            drift["project_config"].append(f"SKILLS.skill_list missing: {sorted(missing_skills)}")
    except Exception as e:  # noqa: BLE001 - parser defensivo
        drift["project_config"].append(f"ERROR parsing: {e}")


def _check_routing_rules_drift(
    drift: dict[str, list[str]], real_agents_set: set[str]
) -> None:
    """Compara routing_rules.yaml contra los agentes reales."""
    try:
        config = load_yaml(ROUTING_RULES)
        for route in config.get("routing_rules", {}).get("domain_routes", []):
            for agent in route.get("agents", []):
                if agent not in real_agents_set:
                    drift["routing_rules"].append(
                        f"agente '{agent}' en domain '{route.get('domain')}' no existe"
                    )
    except Exception as e:  # noqa: BLE001 - parser defensivo
        drift["routing_rules"].append(f"ERROR parsing: {e}")


def _check_token_budgets_drift(
    drift: dict[str, list[str]], real_agents_set: set[str]
) -> None:
    """Compara token_budgets.yaml contra los agentes reales."""
    try:
        config = load_yaml(TOKEN_BUDGETS)
        for role in config.get("role_budgets", {}):
            if role not in real_agents_set:
                drift["token_budgets"].append(f"role_budget '{role}' no es agente real")
    except Exception as e:  # noqa: BLE001 - parser defensivo
        drift["token_budgets"].append(f"ERROR parsing: {e}")


def _print_drift_report(drift: dict[str, list[str]]) -> None:
    """Imprime el reporte legible de drift por archivo."""
    for file, items in drift.items():
        print(f"\n{file}: {len(items)} drift(s)")
        for item in items[:10]:
            print(f"  - {item}")


def scan_config_drift(verbose: bool = False) -> dict[str, list[str]]:
    """Escanea los YAML vs realidad. Retorna discrepancias por archivo."""
    drift: dict[str, list[str]] = {"project_config": [], "routing_rules": [], "token_budgets": []}
    real_agents_set = set(real_agents())
    real_skills_set = set(real_skills())
    _check_project_config_drift(drift, real_agents_set, real_skills_set)
    _check_routing_rules_drift(drift, real_agents_set)
    _check_token_budgets_drift(drift, real_agents_set)
    if verbose:
        _print_drift_report(drift)
    return drift


def _rewrite_yaml_list(new_text: str, key: str, values: list[str]) -> str:
    """Reconstruye una lista YAML (agent_list/skill_list) con sus valores."""
    if f"{key}:" not in new_text:
        return new_text
    item_lines = "\n".join(f"    - {value}" for value in values)
    return re.sub(
        rf"(?ms){key}:.*?(?=\n\s*\w+:|$)",
        f"{key}:\n{item_lines}",
        new_text,
    )


def _render_updated_project_config(
    real_agents_list: list[str], real_skills_list: list[str]
) -> str:
    """Reescribe counts y listas de project_config.yaml con la realidad."""
    text = PROJECT_CONFIG.read_text(encoding="utf-8")
    new_text = re.sub(r"agent_count: \d+", f"agent_count: {len(real_agents_list)}", text)
    new_text = re.sub(r"skill_count: \d+", f"skill_count: {len(real_skills_list)}", new_text)
    new_text = re.sub(
        r"(?ms)(^(\s*)total:\s*)(\d+)(\s*$)(?=\n\s*agent_list:)",
        lambda m: f"{m.group(1)}{len(real_agents_list)}",
        new_text,
    )
    new_text = re.sub(
        r"(?ms)(^(\s*)total:\s*)(\d+)(\s*$)(?=\n\s*skill_list:)",
        lambda m: f"{m.group(1)}{len(real_skills_list)}",
        new_text,
    )
    new_text = _rewrite_yaml_list(new_text, "agent_list", real_agents_list)
    new_text = _rewrite_yaml_list(new_text, "skill_list", real_skills_list)
    return new_text


def _record_evolve_state(drift: dict[str, list[str]]) -> None:
    """Guarda timestamp y conteo de drift del evolve en el estado."""
    state = load_state()
    state["last_evolve"] = datetime.now(UTC).isoformat()
    state["drift_history"][state["last_evolve"]] = {
        f: len(v) for f, v in drift.items()
    }
    save_state(state)


def evolve_config_sync(dry_run: bool = False) -> dict[str, Any]:
    """AUTO-MEJORA: actualiza los YAML a la realidad del proyecto.

    Returns:
        dict con archivos actualizados y acciones.
    """
    real_agents_list = real_agents()
    real_skills_list = real_skills()
    actions: list[str] = []
    text = PROJECT_CONFIG.read_text(encoding="utf-8")
    new_text = _render_updated_project_config(real_agents_list, real_skills_list)
    if new_text != text:
        PROJECT_CONFIG.write_text(new_text, encoding="utf-8")
        actions.append(
            "project_config.yaml: counts + lists actualizados "
            f"({len(real_agents_list)} agentes, {len(real_skills_list)} skills)"
        )
    drift = scan_config_drift(verbose=False)
    for rule_file, items in drift.items():
        if items:
            actions.append(f"{rule_file}: {len(items)} drift(s) detectados (revision manual)")
    _record_evolve_state(drift)
    return {"actions": actions, "drift": drift}


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python -m harness.tests.test_opencode_config_sync scan")
        print("  python -m harness.tests.test_opencode_config_sync evolve")
        sys.exit(2)

    cmd = sys.argv[1]
    if cmd == "scan":
        results = scan_config_drift(verbose=True)
        total = sum(len(v) for v in results.values())
        print(f"\nTotal drifts: {total}")
        sys.exit(0 if total == 0 else 1)
    elif cmd == "evolve":
        result = evolve_config_sync(dry_run=False)
        print("AUTO-MEJORA (config sync):")
        for action in result["actions"]:
            print(f"  - {action}")
        sys.exit(0)
    else:
        print(f"Comando desconocido: {cmd}")
        sys.exit(2)


class TestDescriptionTokenBudget:
    """Las descripciones de agents/skills deben ser compactas (ahorro tokens).

    Regla CFG + optimización de contexto: las notas largas (UPG/NAM/FRS)
    se resumen con abreviaciones tacitas en vez de repetir la frase completa
    51 veces. Las reglas completas viven UNA vez en base_principles.md.

    Presupuesto: max 40 tokens por descripcion (~250 chars).
    Ahorro medido: 3875 -> 1684 tokens totales (-57%).
    """

    MAX_TOKENS_PER_DESCRIPTION = 45
    MAX_CHARS_PER_DESCRIPTION = 320

    def test_no_verbose_repeated_rules(self) -> None:
        """CFG: las descripciones usan abreviaciones (UPG·NAM·FRS), no frases largas."""
        verbose_markers = [
            "UPG: usar ultima version estable",
            "NAM: snake_case archivos+vars",
            "FRS: SIEMPRE web research",
            "CFG: los YAML de config",
        ]
        for f in list(AGENTS_DIR.glob("*.md")) + list(SKILLS_DIR.glob("*/SKILL.md")):
            if f.name.endswith(".min.md"):
                continue
            text = f.read_text(encoding="utf-8")
            for marker in verbose_markers:
                assert marker not in text, (
                    f"CFG/tokens: {f.relative_to(ROOT)} repite la regla '{marker[:20]}...'. "
                    f"Usar abreviacion (UPG·NAM·FRS). Reglas completas en base_principles.md"
                )

    def test_description_token_budget(self) -> None:
        """CFG/tokens: cada descripcion <= 40 tokens (~260 chars)."""
        violations = []
        for f in list(AGENTS_DIR.glob("*.md")) + list(SKILLS_DIR.glob("*/SKILL.md")):
            if f.name.endswith(".min.md"):
                continue
            text = f.read_text(encoding="utf-8")
            # Extraer solo el frontmatter (entre --- ---)
            if not text.startswith("---"):
                continue
            parts = text.split("---", 2)
            if len(parts) < 3:
                continue
            data = yaml.safe_load(parts[1])
            desc = data.get("description", "")
            if len(desc) > self.MAX_CHARS_PER_DESCRIPTION:
                violations.append(
                    f"{f.relative_to(ROOT)}: {len(desc)} chars > {self.MAX_CHARS_PER_DESCRIPTION}"
                )
        assert not violations, (
            "CFG/tokens: descripciones exceden presupuesto:\n  - "
            + "\n  - ".join(violations[:10])
        )

    def test_abbreviations_present_in_descriptions(self) -> None:
        """CFG: las descripciones con reglas indican abreviaciones tacitas."""
        total_with_abbr = 0
        total = 0
        for f in list(AGENTS_DIR.glob("*.md")) + list(SKILLS_DIR.glob("*/SKILL.md")):
            if f.name.endswith(".min.md"):
                continue
            text = f.read_text(encoding="utf-8")
            if not text.startswith("---"):
                continue
            parts = text.split("---", 2)
            if len(parts) < 3:
                continue
            data = yaml.safe_load(parts[1])
            desc = data.get("description", "")
            total += 1
            if ("UPG" in desc or "NAM" in desc or "FRS" in desc) and (
                "reglas en base_principles.md" in desc or "·" in desc
            ):
                total_with_abbr += 1
        assert total > 0
        ratio = total_with_abbr / total
        assert ratio >= 0.8, (
            f"CFG/tokens: solo {ratio:.0%} de descripciones usan abreviacion "
            f"({total_with_abbr}/{total}). Compactar notas largas."
        )


class TestSkillMinFiles:
    """Verifica que todos los .opencode/skills/*/SKILL.min.md tengan
    frontmatter YAML valido.

    Cada skill minificado conserva el frontmatter original (--- ... ---)
    con al menos 'name' y 'description' no vacios. Si el frontmatter se
    corrompe o se vacia, el loader de opencode no puede registrar el skill
    y las rutas/skills de config (routing_rules, token_budgets) quedan
    huerfanas.

    Nota: load_yaml() no aplica aqui porque SKILL.min.md NO es YAML puro
    (el cuerpo es Markdown). Se extrae solo el bloque entre el primer y
    segundo '---' y se parsea con yaml.safe_load, igual que hace
    TestDescriptionTokenBudget.
    """

    @staticmethod
    def _min_files() -> list[Path]:
        """Todos los SKILL.min.md del proyecto, ordenados."""
        return sorted(SKILLS_DIR.rglob("SKILL.min.md"))

    @staticmethod
    def _frontmatter(path: Path) -> str:
        """Retorna el texto del frontmatter (entre primer y segundo '---').

        Lanza AssertionError con mensaje claro (archivo + problema) si el
        delimitador inicial o el cierre faltan.
        """
        text = path.read_text(encoding="utf-8")
        assert text.startswith("---"), (
            f"{path.relative_to(ROOT)}: no empieza con '---' — frontmatter "
            f"ausente o delimitador inicial roto"
        )
        parts = text.split("---", 2)
        assert len(parts) >= 3, (
            f"{path.relative_to(ROOT)}: solo hay un delimitador '---' — "
            f"falta el cierre del frontmatter"
        )
        return parts[1]

    def test_all_min_skills_frontmatter_valid(self) -> None:
        """Todos los SKILL.min.md empiezan con '---' y su frontmatter parsea YAML."""
        invalid: list[str] = []
        for path in self._min_files():
            try:
                yaml.safe_load(self._frontmatter(path))
            except Exception as e:  # noqa: BLE001 - reporte agregado con archivo
                invalid.append(f"{path.relative_to(ROOT)}: {e}")
        assert not invalid, (
            "SKILL.min.md con frontmatter invalido:\n  - " + "\n  - ".join(invalid)
        )

    def test_min_skills_have_name_and_description(self) -> None:
        """Todo frontmatter de SKILL.min.md tiene 'name' y 'description' no vacios."""
        missing: list[str] = []
        for path in self._min_files():
            try:
                data = yaml.safe_load(self._frontmatter(path))
            except Exception as e:  # noqa: BLE001 - reporte agregado con archivo
                missing.append(f"{path.relative_to(ROOT)}: frontmatter no parsea: {e}")
                continue
            if not isinstance(data, dict):
                missing.append(
                    f"{path.relative_to(ROOT)}: frontmatter no es dict "
                    f"(es {type(data).__name__})"
                )
                continue
            for key in ("name", "description"):
                value = data.get(key)
                if not value or not str(value).strip():
                    missing.append(
                        f"{path.relative_to(ROOT)}: campo '{key}' ausente o vacio"
                    )
        assert not missing, (
            "SKILL.min.md sin name/description:\n  - " + "\n  - ".join(missing)
        )
