"""
Tests para organizational_layer.py — Capa organizacional IMACS.

Cubre: asignación de roles Belbin, matriz RACI, validación de restricciones,
presets organizacionales, serialización, ciclos de vida completo y
especificaciones TeamSpec.

Basado en arXiv:2607.25446 (IMACS) — Decoupling Who, How, and Which.
"""


from __future__ import annotations

import json

from harness.orchestrator.organizational_layer import (
    BelbinRole,
    CollaborationProtocol,
    MintzbergCoordination,
    OrganizationalLayer,
)


def _build_workflow_layer() -> OrganizationalLayer:
    """Crea una capa desde preset belbin con modelos y RACI de prueba."""
    layer = OrganizationalLayer.from_preset_belbin()
    assert layer.agent_count == 5
    layer.bind_model("coordinator", "deepseek-v4-pro")
    layer.bind_model("builder", "deepseek-v4-flash")
    layer.bind_model("scientist", "qwen3.7-plus")
    layer.create_raci(
        "implement-api",
        responsible="builder",
        accountable="coordinator",
        consulted=["scientist"],
        informed=["guardian"],
    )
    layer.create_raci(
        "review-code",
        responsible="guardian",
        accountable="coordinator",
    )
    return layer


class TestOrganizationalLayerLifecycle:
    """Tests de integración: ciclo de vida completo de la capa."""

    def test_full_workflow(self):
        """Flujo completo: preset → asignaciones → RACI → exportar."""
        layer = _build_workflow_layer()
        assert layer.get_accountable_for_task("implement-api") == "coordinator"
        assert layer.get_responsible_for_task("review-code") == "guardian"
        assert layer.get_accountable_for_task("void") is None
        layer.coordination = MintzbergCoordination.STANDARD_PROCESSES
        assert layer.coordination is MintzbergCoordination.STANDARD_PROCESSES
        spec = layer.to_spec()
        assert spec.name == "belbin"
        assert len(spec.raci_assignments) == 2
        assert spec.coordination is MintzbergCoordination.STANDARD_PROCESSES
        parsed = json.loads(layer.to_json())
        assert parsed["team_name"] == "belbin"
        assert len(parsed["raci"]) == 2
        layer.clear()
        assert layer.agent_count == 0
        assert layer.team_name == "default"

    def test_preset_switch(self):
        """Cambiar de preset organizacional debe ser limpio."""
        layer = OrganizationalLayer.from_preset_belbin()
        assert layer.team_name == "belbin"
        assert layer.agent_count == 5

        # Cambiar a adhocracy (crear nueva instancia)
        layer2 = OrganizationalLayer.from_preset_adhocracy()
        assert layer2.team_name == "adhocracy"
        assert layer2.agent_count == 3
        assert layer2.get_role("lead") is BelbinRole.SHAPER
        assert layer2.get_role("creator") is BelbinRole.SPECIALIST

    def test_repr_output(self):
        """__repr__ debe mostrar información relevante."""
        layer = OrganizationalLayer.from_preset_belbin()
        rep = repr(layer)
        assert "belbin" in rep
        assert "5" in rep
        assert "mutual_adjustment" in rep


class TestCollaborationProtocol:
    """Tests del enum CollaborationProtocol (capa WHICH)."""

    def test_all_protocols_defined(self):
        """Deben existir los 6 protocolos base de IMACS."""
        expected = {
            "VOTING",
            "DEBATE",
            "MOA",
            "BLENDER",
            "REFLEXION",
            "PLAN_EXECUTE",
        }
        actual = {p.name for p in CollaborationProtocol}
        assert actual == expected

    def test_get_active_protocol_default(self):
        """get_active_protocol debe retornar VOTING por defecto."""
        layer = OrganizationalLayer()
        assert layer.get_active_protocol() is CollaborationProtocol.VOTING

    def test_values_are_strings(self):
        """Todos los valores del enum deben ser strings."""
        for p in CollaborationProtocol:
            assert isinstance(p.value, str)
