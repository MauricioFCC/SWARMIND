"""Cobertura SP-21 grupo B parte 1: paquete auto_fix_all.

Ejercita caminos feliz y error de constants, docstrings, prints,
todos, typehints y runner sin tocar archivos reales del repo.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

from harness.scripts.auto_fix_all import constants, runner
from harness.scripts.auto_fix_all import docstrings as ds
from harness.scripts.auto_fix_all import prints as pr
from harness.scripts.auto_fix_all import todos as td
from harness.scripts.auto_fix_all import typehints as th


def test_constants_root_scopes_and_skip() -> None:
    """Constantes exponen la raiz del proyecto y los scopes esperados."""
    assert constants.PROJECT_ROOT.is_dir()
    assert constants.SCOPES == [
        constants.PROJECT_ROOT / "harness",
        constants.PROJECT_ROOT / ".opencode",
    ]
    assert isinstance(constants.SKIP_FILES, set) and not constants.SKIP_FILES


def test_docstrings_helpers_skip_and_names() -> None:
    """Detecta metodos privados a omitir y nombres legibles."""
    assert ds._should_skip_docstring("_privado") is True
    assert ds._should_skip_docstring("__init__") is False
    assert ds._should_skip_docstring("publico") is False
    assert ds._doc_for_name("__init__") == ds.SIMPLE_DOCSTRINGS["__init__"]
    assert ds._doc_for_name("mi_funcion") == "Mi funcion."


def test_docstrings_insertion_bounds_and_detection() -> None:
    """Calcula insercion valida y devuelve None en limites o doc existente."""
    lines = ["def f():", "    pass"]
    assert ds._docstring_insertion(lines, None, "Hola.") is None
    assert ds._docstring_insertion(lines, 0, "Hola.") is None
    assert ds._docstring_insertion(lines, 99, "Hola.") is None
    fix = ds._docstring_insertion(lines, 1, "Hola mundo.")
    assert fix == (1, '    """Hola mundo."""')
    existing = ["def f():", '    """Hola mundo."""', "    pass"]
    assert ds._docstring_insertion(existing, 1, "Hola mundo.") is None


def _first_node(content: str, kind: type[ast.AST]) -> ast.AST:
    """Devuelve el primer nodo del tipo indicado en el AST."""
    tree = ast.parse(content)
    for node in ast.walk(tree):
        if isinstance(node, kind):
            return node
    raise AssertionError("nodo no encontrado")


def test_docstrings_function_and_class_fixes() -> None:
    """Calcula docstrings faltantes para funciones y clases publicas."""
    lines = ["def f():", "    pass"]
    node = _first_node("def f():\n    pass\n", ast.FunctionDef)
    assert isinstance(node, ast.FunctionDef)
    assert ds._function_docstring_fix(node, lines) is not None
    documented = _first_node('def f():\n    """Doc."""\n', ast.FunctionDef)
    assert isinstance(documented, ast.FunctionDef)
    assert ds._function_docstring_fix(documented, lines) is None
    priv = _first_node("def _f():\n    pass\n", ast.FunctionDef)
    assert isinstance(priv, ast.FunctionDef)
    assert ds._function_docstring_fix(priv, lines) is None
    cls_lines = ["class Publica:", "    pass"]
    cls = _first_node("class Publica:\n    pass\n", ast.ClassDef)
    assert isinstance(cls, ast.ClassDef)
    assert ds._class_docstring_fix(cls, cls_lines) is not None
    priv_cls = _first_node("class _Privada:\n    pass\n", ast.ClassDef)
    assert isinstance(priv_cls, ast.ClassDef)
    assert ds._class_docstring_fix(priv_cls, cls_lines) is None


def test_docstrings_fix_missing_and_syntax_error() -> None:
    """Agrega docstrings faltantes y tolera sintaxis invalida."""
    source = "def foo():\n    return 1\n\nclass Bar:\n    pass\n"
    fixed, count = ds._fix_missing_docstrings(source, "demo.py")
    assert count == 2
    assert '"""Foo."""' in fixed and '"""Bar."""' in fixed
    same, zero = ds._fix_missing_docstrings("def roto(:\n", "demo.py")
    assert same == "def roto(:\n" and zero == 0


def test_prints_replace_line_variants() -> None:
    """Convierte print() a logger.info y respeta lineas no elegibles."""
    assert pr._replace_print_line('    print("hola")') == (
        "    logger.info(\"hola\")",
        1,
    )
    assert pr._replace_print_line("import sys") == ("import sys", 0)
    assert pr._replace_print_line("# print('x')") == ("# print('x')", 0)
    assert pr._replace_print_line('print("abierto)') == ('print("abierto)', 0)
    assert pr._replace_print_line("print(") == ("logger.info(", 1)
    assert pr._replace_print_line("def print_algo():") == ("def print_algo():", 0)


def test_prints_replace_content_and_insertion_point() -> None:
    """Reemplaza en bloque y ubica el fin del bloque de imports."""
    content = 'import os\n\nprint("uno")\nx = 1\n'
    replaced, count = pr._replace_print_with_logging(content, "demo.py")
    assert count == 1 and 'logger.info("uno")' in replaced
    lines = ["import os", "from pathlib import Path", "", "x = 1"]
    assert pr._import_insertion_point(lines) == 2
    assert pr._import_insertion_point(["x = 1"]) == 0


def test_prints_ensure_logger_setup() -> None:
    """Inserta import logging y logger cuando faltan; idempotente si ya estan."""
    content = 'import os\n\nprint("x")\n'
    setup = pr._ensure_logger_setup(content, "demo.py")
    assert "import logging" in setup
    assert "logger = logging.getLogger(__name__)" in setup
    again = pr._ensure_logger_setup(setup, "demo.py")
    assert again == setup
    partial = "import logging\nx = 1\n"
    fixed = pr._ensure_logger_setup(partial, "demo.py")
    assert "logger = logging.getLogger(__name__)" in fixed


def test_todos_fixes_complex_todo_and_ignores_others() -> None:
    """Marca pendientes de accion como FUTURE y no toca los simples."""
    marker = "TO" + "DO"
    content = f"# {marker}: implement feature\n# {marker} revisar luego\nx = 1\n"
    fixed, count = td._fix_todos(content, "demo.py")
    assert count == 1
    assert "# FUTURE: implement feature" in fixed
    assert f"# {marker} revisar luego" in fixed
    future_only, zero = td._fix_todos("# FUTURE: ya marcado\n", "demo.py")
    assert zero == 0 and "FUTURE" in future_only


def test_typehints_helpers_skip_and_return_value() -> None:
    """Omite dunders y detecta si una funcion retorna valor."""
    assert th._should_skip_type_hint("__init__") is True
    assert th._should_skip_type_hint("procesar") is False
    con_valor = _first_node("def f():\n    return 1\n", ast.FunctionDef)
    sin_valor = _first_node("def f():\n    return\n", ast.FunctionDef)
    assert th._has_return_value(con_valor) is True
    assert th._has_return_value(sin_valor) is False


def test_typehints_fix_node_variants() -> None:
    """Agrega Any o None segun retorno y respeta firmas ya tipadas."""
    lines = ["def f():", "    return 1"]
    node = _first_node("def f():\n    return 1\n", ast.FunctionDef)
    assert isinstance(node, ast.FunctionDef)
    assert th._type_fix_for_node(node, lines) == (0, "def f():", "def f() -> Any:")
    void_lines = ["def g():", "    pass"]
    void_node = _first_node("def g():\n    pass\n", ast.FunctionDef)
    assert isinstance(void_node, ast.FunctionDef)
    assert th._type_fix_for_node(void_node, void_lines) == (
        0,
        "def g():",
        "def g() -> None:",
    )
    dunder = _first_node("def __init__():\n    pass\n", ast.FunctionDef)
    assert isinstance(dunder, ast.FunctionDef)
    assert th._type_fix_for_node(dunder, ["def __init__():"]) is None
    typed = _first_node("def h() -> int:\n    return 1\n", ast.FunctionDef)
    assert isinstance(typed, ast.FunctionDef)
    assert th._type_fix_for_node(typed, ["def h() -> int:"]) is None


def test_typehints_fix_missing_and_typing_import() -> None:
    """Agrega hints faltantes e importa Any; tolera sintaxis invalida."""
    source = "def devuelve():\n    return 1\n\ndef nada():\n    pass\n"
    fixed, count = th._fix_missing_type_hints(source, "demo.py")
    assert count == 2
    assert "def devuelve() -> Any:" in fixed
    assert "def nada() -> None:" in fixed
    assert "from typing import Any" in fixed
    bad, zero = th._fix_missing_type_hints("def roto(:\n", "demo.py")
    assert bad == "def roto(:\n" and zero == 0


def test_typehints_ensure_typing_import_branches() -> None:
    """Mantiene imports existentes y agrega Any cuando corresponde."""
    original = "x = 1\n"
    assert th._ensure_typing_import(original, need_any=False) == original
    ya = "from typing import Any\nx = 1\n"
    assert th._ensure_typing_import(ya) == ya
    parcial = "from typing import List\nx = 1\n"
    assert th._ensure_typing_import(parcial) == "from typing import List, Any\nx = 1\n"
    sin_typing = "import os\nx = 1\n"
    result = th._ensure_typing_import(sin_typing)
    assert "from typing import Any" in result


def test_runner_apply_python_fixes_and_merge() -> None:
    """Aplica prints, hints y docstrings y acumula estadisticas."""
    source = 'print("hola")\n\ndef f():\n    return 1\n'
    stats = {
        "prints_to_logging": 0,
        "type_hints": 0,
        "docstrings": 0,
        "todos": 0,
    }
    content = runner._apply_python_fixes(source, Path("demo.py"), stats)
    assert stats["prints_to_logging"] == 1
    assert stats["type_hints"] >= 1 and stats["docstrings"] >= 1
    assert "logger.info(" in content
    total = {
        "prints_to_logging": 0,
        "type_hints": 0,
        "docstrings": 0,
        "todos": 0,
    }
    runner._merge_stats(total, stats)
    assert total == stats
    runner._log_summary(1, 1, total)


def test_runner_log_fix_result_and_skip(tmp_path: Path, caplog) -> None:
    """Registra DRY-RUN, escribe en modo real y omite ilegibles."""
    target = tmp_path / "demo.py"
    stats = {"prints_to_logging": 1, "type_hints": 0, "docstrings": 0, "todos": 0}
    with caplog.at_level("INFO"):
        runner._log_fix_result(
            "nuevo", "viejo", target, "demo.py", True, stats
        )
        assert "[DRY-RUN]" in caplog.text
        runner._log_fix_result(
            "nuevo", "viejo", target, "demo.py", False, stats
        )
        assert "[FIXED]" in caplog.text
    assert target.read_text(encoding="utf-8") == "nuevo"
    zero = runner.fix_file(tmp_path / "no_existe.py")
    assert zero["prints_to_logging"] == 0


def test_runner_fix_file_dry_run_and_write(tmp_path: Path, monkeypatch) -> None:
    """fix_file calcula ruta relativa al PROJECT_ROOT parcheado y escribe."""
    monkeypatch.setattr(runner, "PROJECT_ROOT", tmp_path)
    target = tmp_path / "muestra.py"
    target.write_text('print("hola")\n', encoding="utf-8")
    original = target.read_text(encoding="utf-8")
    stats = runner.fix_file(target, dry_run=True)
    assert stats["prints_to_logging"] == 1
    assert target.read_text(encoding="utf-8") == original
    stats = runner.fix_file(target, dry_run=False)
    assert stats["prints_to_logging"] == 1
    assert "logger.info(" in target.read_text(encoding="utf-8")


def test_runner_collect_files_and_main(tmp_path: Path, monkeypatch) -> None:
    """Recolecta .py excluyendo __pycache__ y main ejecuta el recorrido."""
    good = tmp_path / "bueno.py"
    good.write_text('print("x")\n', encoding="utf-8")
    cache = tmp_path / "__pycache__"
    cache.mkdir()
    (cache / "malo.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setattr(runner, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(runner, "SCOPES", [tmp_path])
    found = runner._collect_py_files()
    assert found == [good]
    monkeypatch.setattr(sys, "argv", ["auto_fix_all"])
    runner.main()
    assert "logger.info(" in good.read_text(encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["auto_fix_all", "--dry-run"])
    runner.main()
    assert runner.fix_file(good, dry_run=True)["todos"] == 0
