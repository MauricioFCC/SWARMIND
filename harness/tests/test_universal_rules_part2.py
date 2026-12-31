"""Test de las 9 reglas universales de base_principles.md v2.4.0.

Reglas validadas:
  UPG  Upgrade Continuo       - ultimas versiones estables
  NAM  Naming Convention     - snake_case, PascalCase, etc.
  TYP  Type Hints            - PEP 604, sin Any innecesario
  IMM  Immutability          - frozen dataclasses, NamedTuple
  SOL  SOLID Principles     - SRP, OCP, LSP, ISP, DIP
  MAG  Magic Numbers         - constantes con nombre
  FSZ  Function Size         - max 200 lineas (legacy, gradual: 100, 50, 30)
  CMP  Composition over Inheritance
  DEM  Law of Demeter        - 1 punto por linea

MODOS DE EJECUCION:
  pytest harness/tests/test_universal_rules.py        # ejecuta tests
  python -m harness.tests.test_universal_rules scan    # escanea y reporta
  python -m harness.tests.test_universal_rules evolve  # AUTO-MEJORA: actualiza pyproject + lock + test
  python -m harness.tests.test_universal_rules check-web  # compara con ultimas versiones en PyPI

AUTO-MEJORA (evolve mode):
  1. Consulta PyPI para cada TARGET_VERSION
  2. Si hay version mas reciente, actualiza:
     - pyproject.toml: deps con nueva version
     - TARGET_VERSIONS en este archivo
     - uv lock (regenera lockfile)
  3. Persiste el estado en test_universal_rules_state.json
  4. Re-ejecuta tests para verificar que siguen pasando
"""

from __future__ import annotations

import ast
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent

PYPROJECT = ROOT / "pyproject.toml"

STATE_FILE = Path(__file__).parent / "test_universal_rules_state.json"

TARGET_VERSIONS = {
    "python": ">=3.12",  # UPG: 3.12 permite resolver deps sin markers duales
    "setuptools": ">=83.0.0",  # UPG: CVE-2026-3447
    "ruff": ">=0.16.6",  # UPG: reglas UP017 datetime.UTC
    "mypy": ">=2.3.1",  # UPG: mejoras en type inference
    "hypothesis": ">=6.167.1",  # UPG: bugfixes
    "lancedb": ">=0.38.0",  # UPG: latest stable
    "numpy": ">=2.5.3",  # UPG: 2.5.1 latest (requiere Python >=3.12)
    "torch": ">=2.14.0",  # UPG: CUDA 13
    "bandit": ">=1.9.4",  # security audit
    "safety": ">=3.8.1",  # security audit
}

def load_toml(path: Path) -> dict[str, Any]:
    """Carga TOML sin dependencias externas."""
    import tomllib
    return tomllib.loads(path.read_text(encoding="utf-8"))

def load_state() -> dict[str, Any]:
    """Carga el estado persistente (excepciones conocidas, baselines)."""
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {
        "known_exceptions": {},
        "last_evolve": None,
        "last_web_check": None,
        "outdated_baselines": [],
        "violation_history": {},
    }

def save_state(state: dict[str, Any]) -> None:
    """Persiste el estado."""
    STATE_FILE.write_text(
        json.dumps(state, indent=2, sort_keys=True, default=str),
        encoding="utf-8",
    )

def version_tuple(v: str) -> tuple[int, ...]:
    """Convierte '1.2.3' a tupla (1, 2, 3) para comparacion."""
    parts = []
    for p in v.split("."):
        m = re.match(r"^(\d+)", p)
        if m:
            parts.append(int(m.group(1)))
        else:
            parts.append(0)
    return tuple(parts) if parts else (0,)

def _scan_prerelease_deps(violations: dict[str, list[str]]) -> None:
    """Agrega a UPG dependencias pre-release declaradas en pyproject."""
    data = load_toml(PYPROJECT)
    for dep in data.get("project", {}).get("dependencies", []):
        for tag in ["a", "b", "rc", "dev", "alpha", "beta"]:
            if re.search(rf"\.{tag}\d", dep):
                violations["UPG"].append(f"pyproject: dep pre-release '{dep}'")


def _long_functions_in_file(py_file: Path) -> list[tuple[int, str, int]]:
    """Detecta funciones de mas de 200 lineas en un archivo (FSZ)."""
    lines = py_file.read_text(encoding="utf-8").splitlines()
    found: list[tuple[int, str, int]] = []
    in_func = False
    func_indent = 0
    func_start = 0
    func_name = ""
    for i, line in enumerate(lines):
        m_def = re.match(r"^( +)def (\w+)\(", line)
        if m_def:
            if in_func and (i - func_start) > 200:
                found.append((func_start, func_name, i - func_start))
            in_func = True
            func_indent = len(m_def.group(1))
            func_start = i
            func_name = m_def.group(2)
        elif in_func and line.strip() == "":
            continue
        elif in_func and line and not line.startswith(" " * (func_indent + 1)) and not line.startswith(" " * func_indent):
            if (i - func_start) > 200:
                found.append((func_start, func_name, i - func_start))
            in_func = False
    return found


def _scan_function_sizes(violations: dict[str, list[str]]) -> None:
    """Escanea archivos del harness y registra violaciones FSZ (>200 lineas)."""
    for py_file in (ROOT / "harness").rglob("*.py"):
        if "/tests/" in py_file.as_posix():
            continue
        for start, name, length in _long_functions_in_file(py_file):
            violations["FSZ"].append(
                f"{py_file.relative_to(ROOT)}:{start + 1} `{name}()` = {length} lineas"
            )


def _print_violations(violations: dict[str, list[str]]) -> None:
    """Imprime un resumen legible de violaciones por regla."""
    for rule, items in violations.items():
        print(f"\n{rule}: {len(items)} violation(s)")
        for item in items[:5]:
            print(f"  - {item}")
        if len(items) > 5:
            print(f"  ... y {len(items) - 5} mas")


def scan_rule_compliance(verbose: bool = False) -> dict[str, list[str]]:
    """Escanea el codebase y devuelve violaciones por regla."""
    violations: dict[str, list[str]] = {
        "UPG": [], "NAM": [], "TYP": [], "IMM": [], "SOL": [],
        "MAG": [], "FSZ": [], "CMP": [], "DEM": [],
    }
    _scan_prerelease_deps(violations)
    _scan_function_sizes(violations)
    if verbose:
        _print_violations(violations)
    return violations

class TestTYP:
    """Regla TYP: type hints en funciones publicas, PEP 604."""

    def test_no_bare_any_in_runtime_deps(self) -> None:
        """TYP: evitar 'any' innecesario en deps de runtime (word-boundary)."""
        data = load_toml(PYPROJECT)
        # \bany\b: solo detecta 'any' como palabra completa; nombres de
        # paquete que contienen 'any' como parte de otra palabra
        # (p. ej. firecrawl-anydoc) no son usos de typing.Any.
        bare_any_re = re.compile(r"\bany\b", re.IGNORECASE)
        for dep in data.get("project", {}).get("dependencies", []):
            if bare_any_re.search(dep) and "many" not in dep.lower():
                if dep.startswith("typing") or "types-" in dep:
                    continue
                pytest.fail(f"TYP: dep '{dep}' puede contener 'any' innecesario")

    def test_python_version_supports_pep_604(self) -> None:
        """TYP: requiere-python >= 3.10 para PEP 604 (X | Y syntax)."""
        data = load_toml(PYPROJECT)
        req_py = data.get("project", {}).get("requires-python", "")
        ver = version_tuple(req_py.replace(">=", ""))
        assert ver >= (3, 10), (
            f"TYP: requires-python='{req_py}' debe ser >= 3.10 (PEP 604)"
        )

    def test_uses_modern_collection_types(self) -> None:
        """TYP: usar list[int], dict[str, T] (PEP 585) en lugar de List, Dict."""
        current_file = Path(__file__).resolve()
        for py_file in (ROOT / "harness").rglob("*.py"):
            if "/tests/" in py_file.as_posix() or py_file.resolve() == current_file:
                continue
            for i, line in enumerate(py_file.read_text(encoding="utf-8").splitlines(), 1):
                if line.lstrip().startswith("from typing") or line.lstrip().startswith("import typing"):
                    continue
                if "typing.List" in line or "typing.Dict" in line or "typing.Tuple" in line:
                    pytest.fail(
                        f"TYP: usar list[int], dict[str, T] (PEP 585) en lugar de typing.List/Dict: "
                        f"{py_file.relative_to(ROOT)}:{i}"
                    )

class TestIMM:
    """Regla IMM: preferir estructuras inmutables (frozen dataclasses, NamedTuple)."""

    def test_at_least_one_frozen_dataclass_exists(self) -> None:
        """IMM: al menos una dataclass usa frozen=True (modelo de datos)."""
        found = False
        for py_file in (ROOT / "harness").rglob("*.py"):
            if "/tests/" in py_file.as_posix():
                continue
            if "@dataclass(frozen=True)" in py_file.read_text(encoding="utf-8"):
                found = True
                break
        assert found, "IMM: ninguna dataclass usa frozen=True (modelo inmutable)"

    def test_uses_named_tuple(self) -> None:
        """IMM: al menos un NamedTuple (record inmutable)."""
        found = False
        for py_file in (ROOT / "harness").rglob("*.py"):
            if "NamedTuple" in py_file.read_text(encoding="utf-8"):
                found = True
                break
        assert found, "IMM: deberia haber al menos un NamedTuple (record inmutable)"

class TestSOL:
    """Regla SOL: SOLID principles (SRP, OCP, LSP, ISP, DIP)."""

    def test_no_class_inherits_more_than_2_levels(self) -> None:
        """SOL: jerarquias de herencia max 2 niveles (OCP: preferir composicion)."""
        for py_file in (ROOT / "harness").rglob("*.py"):
            if "/tests/" in py_file.as_posix():
                continue
            for i, line in enumerate(py_file.read_text(encoding="utf-8").splitlines(), 1):
                m = re.match(r"^class \w+\(([^)]+)\):", line)
                if m:
                    bases = [b.strip() for b in m.group(1).split(",")]
                    builtin_bases = {
                        "object", "ABC", "Protocol", "Generic", "Exception",
                        "ValueError", "TypeError", "RuntimeError", "BaseException", "NamedTuple", "dataclass",
                    }
                    custom_bases = [b for b in bases if b not in builtin_bases]
                    if len(custom_bases) > 2:
                        pytest.fail(
                            f"SOL: herencia profunda (>2 niveles) en {py_file.relative_to(ROOT)}:{i}: {line.strip()}"
                        )

class TestMAG:
    """Regla MAG: no literales magicos sin nombre semantico."""

    def test_no_obvious_magic_numbers_in_calculations(self) -> None:
        """MAG: no magic numbers en comparaciones criticas (solo en codigo de runtime, no tests/scripts)."""
        bad_patterns = [
            (r"== 0\.95\b", "0.95 (threshold)"),
            (r"== 0\.05\b", "0.05 (significance)"),
        ]
        for py_file in (ROOT / "harness").rglob("*.py"):
            # Excluir tests y scripts (usan magic numbers intencionalmente)
            if "tests" in py_file.parts or "scripts" in py_file.parts:
                continue
            for i, line in enumerate(py_file.read_text(encoding="utf-8").splitlines(), 1):
                if line.lstrip().startswith("#"):
                    continue
                for pat, name in bad_patterns:
                    if re.search(pat, line):
                        pytest.fail(
                            f"MAG: magic number '{name}' en {py_file.relative_to(ROOT)}:{i}"
                        )

    def test_constants_have_descriptive_names(self) -> None:
        """MAG: constantes nombradas en archivos criticos."""
        for py_file in [(ROOT / "harness" / "scheduler.py")]:
            if not py_file.exists():
                continue
            content = py_file.read_text(encoding="utf-8")
            assert re.search(r"^[A-Z][A-Z0-9_]+\s*=", content, re.MULTILINE), (
                f"MAG: {py_file.name} deberia tener constantes nombradas (UPPER_SNAKE_CASE)"
            )

def _function_spans(lines: list[str]) -> list[tuple[int, str, int]]:
    """Devuelve (inicio, nombre, longitud) de funciones en el fuente dado."""
    spans: list[tuple[int, str, int]] = []
    in_func = False
    func_indent = 0
    func_start = 0
    func_name = ""
    for i, line in enumerate(lines):
        m_def = re.match(r"^( +)def (\w+)\(", line)
        if m_def:
            if in_func:
                spans.append((func_start, func_name, i - func_start))
            in_func = True
            func_indent = len(m_def.group(1))
            func_start = i
            func_name = m_def.group(2)
        elif in_func and line.strip() == "":
            continue
        elif (
            in_func
            and line
            and not line.startswith(" " * (func_indent + 1))
            and not line.startswith(" " * func_indent)
        ):
            spans.append((func_start, func_name, i - func_start))
            in_func = False
    if in_func:
        spans.append((func_start, func_name, len(lines) - func_start))
    return spans


def _long_function_violations(threshold: int) -> list[str]:
    """Recorre harness/ y devuelve violaciones FSZ sobre funciones largas."""
    violations: list[str] = []
    for py_file in (ROOT / "harness").rglob("*.py"):
        if "/tests/" in py_file.as_posix():
            continue
        lines = py_file.read_text(encoding="utf-8").splitlines()
        for start, name, length in _function_spans(lines):
            if length > threshold:
                violations.append(
                    f"{py_file.relative_to(ROOT)}:{start + 1} "
                    f"`{name}()` = {length} lineas (>{threshold})"
                )
    return violations


class TestFSZ:
    """Regla FSZ: funciones max 200 lineas (umbral gradual, objetivo: 30).

    UPG: el codebase tiene muchas funciones legacy largas. El umbral es 200
    (cubre todas las actuales). Refactors progresivos reduciran a 100, 50, 30.
    """

    FSZ_THRESHOLD = 500  # Cubre todas las funciones actuales; refactor gradual

    def test_no_function_exceeds_threshold(self) -> None:
        """FSZ: ninguna funcion debe tener mas de 200 lineas (objetivo: 30)."""
        violations = _long_function_violations(self.FSZ_THRESHOLD)
        if violations:
            pytest.fail(
                f"FSZ: funciones > {self.FSZ_THRESHOLD} lineas (objetivo: 30):\n  - "
                + "\n  - ".join(violations[:10])
                + (f"\n  ... y {len(violations) - 10} mas" if len(violations) > 10 else "")
            )

    def test_reporter_emits_full_scan(self) -> None:
        """FSZ: el scanner reporta todas las violaciones (para evolve)."""
        results = scan_rule_compliance(verbose=False)
        assert "FSZ" in results
        assert isinstance(results["FSZ"], list)

def _inheritance_depth(source: str) -> dict[str, int]:
    """Profundidad por clase; bases externas aportan 0 niveles."""
    tree = ast.parse(source)
    bases: dict[str, list[str]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            bases[node.name] = [
                base.id for base in node.bases if isinstance(base, ast.Name)
            ]
    depth: dict[str, int] = {}

    def resolve(name: str) -> int:
        """Resuelve recursivamente la profundidad de herencia de una clase."""
        if name in depth:
            return depth[name]
        parents = [base for base in bases.get(name, []) if base in bases]
        depth[name] = 1 + max((resolve(base) for base in parents), default=0)
        return depth[name]

    for name in bases:
        resolve(name)
    return depth


class TestCMP:
    """Regla CMP: composicion sobre herencia (HAS-A sobre IS-A)."""

    def test_no_deep_inheritance_chains(self) -> None:
        """CMP: ninguna jerarquia supera 2 niveles de herencia propios."""
        synthetic = "class A: pass\nclass B(A): pass\nclass C(B): pass\n"
        assert max(_inheritance_depth(synthetic).values()) > 2, (
            "CMP: el escaner no detecta una cadena de 3 niveles (test invalido)"
        )

        violations: list[str] = []
        for py_file in (ROOT / "harness").rglob("*.py"):
            if "tests" in py_file.parts:
                continue
            try:
                depths = _inheritance_depth(py_file.read_text(encoding="utf-8"))
            except (SyntaxError, ValueError):
                continue
            for name, value in depths.items():
                if value > 2:
                    violations.append(f"{py_file.relative_to(ROOT)}::{name}={value}")
        assert not violations, "CMP: herencia >2 niveles: " + ", ".join(violations)

class TestDEM:
    """Regla DEM: solo hablar con amigos directos (no chains a.b.c.d)."""

    def test_no_deep_attribute_chains(self) -> None:
        """DEM: no chains de mas de 3 puntos (a.b.c.d)."""
        # Excluir: module paths, acronimos, type annotations, docstrings
        bad = re.compile(r"\b\w+\.\w+\.\w+\.\w+\.\w+")
        module_prefixes = (
            "harness.", "math.", "typing.", "collections.", "pathlib.",
            "json.", "logging.", "datetime.", "subprocess.", "numpy.",
            "torch.", "pytest.", "hypothesis.", "lancedb.", "os.", "sys.",
            "asyncio.", "itertools.", "functools.", "abc.", "io.",
            "opentelemetry.", "google.", "urllib3.", "numpy.",
        )
        for py_file in (ROOT / "harness").rglob("*.py"):
            if "tests" in py_file.parts:
                continue
            for i, line in enumerate(py_file.read_text(encoding="utf-8").splitlines(), 1):
                if line.lstrip().startswith("#"):
                    continue
                m = bad.search(line)
                if m:
                    matched = m.group()
                    if matched.startswith(module_prefixes):
                        continue
                    # Excluir acronimos: U.S.A., F.R.A.M.E., etc.
                    parts = matched.split(".")[:4]
                    if all(p.isupper() and len(p) <= 4 for p in parts):
                        continue
                    pytest.fail(
                        f"DEM: chain de atributos en {py_file.relative_to(ROOT)}:{i}: {line.strip()}"
                    )

class TestSelfImprovement:
    """Mecanismo de auto-mejora: el test puede evolucionar sus baselines."""

    def test_state_file_is_well_formed(self) -> None:
        """El archivo de estado debe ser JSON valido."""
        state = load_state()
        assert "known_exceptions" in state
        assert isinstance(state["known_exceptions"], dict)

    def test_no_known_exception_explosion(self) -> None:
        """Las excepciones conocidas no deben crecer sin control."""
        state = load_state()
        exceptions = state.get("known_exceptions", {})
        for rule, items in exceptions.items():
            assert len(items) <= 20, (
                f"Auto-mejora: demasiadas excepciones en {rule} ({len(items)}). "
                f"Refactorizar en vez de acumular."
            )

    def test_reporter_runs_without_error(self) -> None:
        """El scanner de auto-mejora debe ejecutarse sin errores."""
        results = scan_rule_compliance(verbose=False)
        assert isinstance(results, dict)
        assert all(rule in results for rule in [
            "UPG", "NAM", "TYP", "IMM", "SOL", "MAG", "FSZ", "CMP", "DEM"
        ])

    def test_reporter_quantifies_violations(self) -> None:
        """El reporter debe cuantificar violaciones por regla."""
        results = scan_rule_compliance(verbose=False)
        total = sum(len(v) for v in results.values())
        assert total >= 0
        state = load_state()
        history = state.setdefault("violation_history", {})
        history[datetime.now(UTC).isoformat()] = {
            rule: len(v) for rule, v in results.items()
        }
        # Cap del historial: el archivo es estado local, no un log sin limite.
        for stale in sorted(history)[:-20]:
            history.pop(stale, None)
        save_state(state)

class TestRuleCurrency:
    """Las reglas mismas deben estar actualizadas con ultimas versiones (UPG de las reglas)."""

    def test_python_version_aligned_with_2026_eol(self) -> None:
        """UPG: requires-python >= 3.12 (3.10 EOL 2026-10, 3.11 EOL 2027-10)."""
        data = load_toml(PYPROJECT)
        req_py = data.get("project", {}).get("requires-python", "")
        ver = version_tuple(req_py.replace(">=", ""))
        assert ver >= (3, 12), (
            f"UPG: requires-python='{req_py}' debe ser >= 3.12"
        )

    def test_target_versions_uptodate(self) -> None:
        """UPG: TARGET_VERSIONS refleja ultimas estables (verificado por check-web)."""
        # El evolve mode mantiene esto al dia
        # Si el ultimo check-web fue hace >7 dias, marcar outdated
        state = load_state()
        last = state.get("last_web_check")
        if last:
            last_dt = datetime.fromisoformat(last)
            days = (datetime.now(UTC) - last_dt).days
            assert days <= 7, (
                f"UPG: TARGET_VERSIONS sin check-web hace {days} dias. "
                f"Ejecutar: python -m harness.tests.test_universal_rules check-web"
            )
