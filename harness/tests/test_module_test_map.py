"""Tests del mapa modulo -> tests por imports AST (SP-21).

Cubre:
  - extraccion de imports absolutos, relativos, paquetes y no-harness;
  - sintaxis invalida no lanza y devuelve vacio;
  - ``build_map`` distingue tests directos, por import transitivo y sin
    cobertura;
  - baseline decrease-only con ``evaluate_new``;
  - CLI ``--write-baseline``/``--gate``/``--json``.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from harness.quality import module_test_map as mtm

ROOT = Path(__file__).resolve().parents[2]


def _load_cli() -> object:
    """Carga ``scripts/module_test_map.py`` como modulo aislado.

    Returns:
        Modulo ejecutado.
    """
    path = ROOT / "scripts" / "module_test_map.py"
    spec = importlib.util.spec_from_file_location("module_test_map_cli", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_imports_absolute_and_from() -> None:
    """Detecta import absoluto, from-import y padres de paquete."""
    source = (
        "import harness.pkg.mod\n"
        "from harness.quality.review_rules import scan_text\n"
        "import os\n"
        "from . import sibling\n"
    )
    names = mtm.imports_from_source(source, "harness.pkg.mod_extra", is_package=False)
    assert "harness.pkg.mod" in names and "harness.pkg" in names
    assert "harness.quality.review_rules" in names
    assert "harness.pkg.sibling" in names
    assert all(name == "harness" or name.startswith("harness.") for name in names)


def test_imports_relative_package_and_invalid_source() -> None:
    """Resuelve relativos desde __init__ y tolera sintaxis invalida."""
    names = mtm.imports_from_source("from .sub import x\nfrom .. import y\n", "harness.pkg", is_package=True)
    assert "harness.pkg.sub" in names and "harness.y" in names
    assert mtm.imports_from_source("def roto(:\n", "harness.roto") == set()


def _write(path: Path, text: str = "") -> None:
    """Crea un archivo con sus directorios padre."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fixture_tree(root: Path) -> None:
    """Crea un arbol harness minimo con directo, transitivo y huerfano."""
    _write(root / "harness" / "__init__.py")
    _write(root / "harness" / "pkg" / "__init__.py", "from . import mod\n")
    _write(root / "harness" / "pkg" / "mod.py", "from .util import f\n")
    _write(root / "harness" / "pkg" / "util.py", "def f():\n    return 1\n")
    _write(root / "harness" / "orphan.py", "x = 1\n")
    _write(root / "harness" / "tests" / "__init__.py")
    _write(
        root / "harness" / "tests" / "test_mod.py",
        "from harness.pkg.mod import f\n\ndef test_f():\n    assert f()\n",
    )


def test_build_map_direct_transitive_and_uncovered(tmp_path: Path) -> None:
    """Directo, por import transitivo y sin cobertura se distinguen."""
    _fixture_tree(tmp_path)
    report = mtm.build_map(tmp_path)
    modules = report["modules"]
    mod = modules["harness/pkg/mod.py"]
    assert mod["tests_directos"] == ["harness/tests/test_mod.py"]
    assert mod["sin_cobertura"] is False
    util = modules["harness/pkg/util.py"]
    assert util["tests_directos"] == []
    assert util["tests_por_import"] == ["harness/tests/test_mod.py"]
    orphan = modules["harness/orphan.py"]
    assert orphan["sin_cobertura"] is True and orphan["tests_directos"] == []
    assert report["uncovered"] == ["harness/orphan.py"]
    assert json.dumps(report, sort_keys=True) == json.dumps(mtm.build_map(tmp_path), sort_keys=True)


def test_baseline_roundtrip_and_evaluate_new(tmp_path: Path) -> None:
    """Baseline persiste ordenado y solo bloquea modulos nuevos."""
    path = tmp_path / "base.json"
    mtm.write_baseline(path, ["harness/b.py", "harness/a.py"])
    baseline = mtm.load_baseline(path)
    assert baseline == ["harness/a.py", "harness/b.py"]
    assert mtm.evaluate_new(["harness/a.py"], baseline) == []
    failures = mtm.evaluate_new(["harness/a.py", "harness/c.py"], baseline)
    assert len(failures) == 1 and "harness/c.py" in failures[0]
    assert mtm.load_baseline(tmp_path / "nope.json") == []


def test_cli_write_baseline_gate_and_new_module(tmp_path: Path) -> None:
    """CLI: baseline verde y falla al aparecer un modulo huerfano nuevo."""
    _fixture_tree(tmp_path)
    script = _load_cli()
    script.ROOT = tmp_path
    base = tmp_path / "module_map_baseline.json"
    assert script.main(["--baseline", str(base), "--write-baseline"]) == 0
    assert script.main(["--baseline", str(base), "--gate"]) == 0
    _write(tmp_path / "harness" / "new_orphan.py", "y = 2\n")
    assert script.main(["--baseline", str(base), "--gate"]) == 1
    assert script.main(["--baseline", str(base), "--json"]) == 0


@given(st.text(max_size=120))
def test_imports_never_raise(text: str) -> None:
    """P1: cualquier fuente devuelve un conjunto sin lanzar."""
    assert isinstance(mtm.imports_from_source(text, "harness.x"), set)


def test_module_name_roots_and_packages() -> None:
    """Nombres de modulo para archivo normal, paquete y raiz."""
    root = Path("/repo")
    assert mtm.module_name(root / "harness" / "pkg" / "mod.py", root) == "harness.pkg.mod"
    assert mtm.module_name(root / "harness" / "pkg" / "__init__.py", root) == "harness.pkg"
    assert mtm.module_name(root / "harness" / "common.py", root) == "harness.common"
