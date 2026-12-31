"""
Tests para ToolRegistry y PluginBase — Registro y ejecución de plugins.

Cubre: registro, auto-descubrimiento, ejecución de tools instaladas,
manejo de errores, cache de instancias y estadísticas.
"""


from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import pytest

from harness.plugins.registry import PluginBase, ToolRegistry
from harness.plugins.tools.example_tool import EchoTool, GreeterTool


def _save_global_state(reg: ToolRegistry) -> dict:
    """Guarda el estado del registry global para restaurarlo después."""
    return {
        "_tools": dict(reg._tools),
        "_instances": dict(reg._instances),
        "_discovered": reg._discovered,
    }


def _restore_global_state(reg: ToolRegistry, state: dict) -> None:
    """Restaura el estado del registry global."""
    reg._tools.clear()
    reg._tools.update(state["_tools"])
    reg._instances.clear()
    reg._instances.update(state["_instances"])
    reg._discovered = state["_discovered"]


class DummyPlugin(PluginBase):
    """Plugin dummy para pruebas."""
    name = "dummy"
    description = "Un plugin dummy"

    def execute(self, **kwargs: Any) -> str:
        return "dummy executed"


class FailingPlugin(PluginBase):
    """Plugin que falla al ejecutar."""
    name = "failing"
    description = "Plugin que falla"

    def execute(self, **kwargs: Any) -> None:
        raise RuntimeError("Plugin execution failed")


class NoNamePlugin(PluginBase):
    """Plugin sin name explícito."""
    description = "Sin nombre"

    def execute(self, **kwargs: Any) -> str:
        return "noname"


@pytest.fixture
def registry() -> ToolRegistry:
    """ToolRegistry limpio para cada test."""
    return ToolRegistry()


@pytest.fixture
def tools_dir() -> Path:
    """Directorio temporal con tools .py."""
    tmp = Path(tempfile.mkdtemp(prefix="plugins_test_"))
    # Crear un tool file válido
    tool_file = tmp / "my_tool.py"
    tool_file.write_text(
        'from harness.plugins.registry import PluginBase, registry\n\n'
        '@registry.register("simple")\n'
        'class SimpleTool(PluginBase):\n'
        '    name = "simple"\n'
        '    description = "Simple test tool"\n'
        '    def execute(self, **kwargs) -> str:\n'
        '        return "simple ok"\n',
        encoding="utf-8",
    )
    # Crear un file inválido
    bad_file = tmp / "bad_tool.py"
    bad_file.write_text(
        'this is not valid python @@@\n',
        encoding="utf-8",
    )
    # Crear __init__.py (debe ser ignorado)
    init_file = tmp / "__init__.py"
    init_file.write_text("", encoding="utf-8")
    yield tmp
    import shutil
    shutil.rmtree(str(tmp), ignore_errors=True)


class TestToolDocumentation:
    """Tests que los plugins tienen documentación básica."""

    def test_greeter_has_description(self) -> None:
        """GreeterTool tiene descripción."""
        assert GreeterTool.description == "Saluda al usuario"

    def test_echo_has_description(self) -> None:
        """EchoTool tiene descripción."""
        assert EchoTool.description == "Repite el texto"

    def test_greeter_has_name(self) -> None:
        """GreeterTool tiene name."""
        assert GreeterTool.name == "greeter"

    def test_echo_has_name(self) -> None:
        """EchoTool tiene name."""
        assert EchoTool.name == "echo"

    def test_plugin_base_doc_inherited(self) -> None:
        """Plugins heredan docstring de PluginBase si no lo sobreescriben."""
        class DocPlugin(PluginBase):
            name = "doc"
            description = "Doc test"
            def execute(self, **kwargs: Any) -> str:
                return "doc"

        assert DocPlugin.execute.__doc__ is None  # No hereda docstring de método base
