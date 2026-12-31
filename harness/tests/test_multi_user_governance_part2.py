"""
Tests para MultiUserGovernance — Permisos multi-principal con execution hooks.

arXiv:2606.21856: Verifica el sistema de gobernanza multi-usuario,
incluyendo roles, permisos con herencia, execution hooks, auditoria
y context manager de permisos temporales.
"""


from __future__ import annotations

import pytest

from harness.orchestrator.multi_user_governance import (
    ExecutionHooks,
    MultiUserGovernance,
    Role,
)


@pytest.fixture
def gov() -> MultiUserGovernance:
    """Fixture: MultiUserGovernance sin usuarios."""
    return MultiUserGovernance()


@pytest.fixture
def gov_with_users() -> MultiUserGovernance:
    """Fixture: MultiUserGovernance con un usuario por rol."""
    g = MultiUserGovernance()
    g.add_user("admin1", Role.ADMIN)
    g.add_user("editor1", Role.EDITOR)
    g.add_user("viewer1", Role.VIEWER)
    g.add_user("auditor1", Role.AUDITOR)
    return g


class TestGovernanceSummary:
    """Resumen del estado del sistema de gobernanza."""

    def test_get_summary_structure(self, gov_with_users: MultiUserGovernance) -> None:
        """
        get_summary() debe retornar un dict con las claves esperadas.
        """
        summary = gov_with_users.get_summary()
        assert "total_users" in summary
        assert "users_by_role" in summary
        assert "total_permissions" in summary
        assert "audit_entries" in summary
        assert "hooks_configured" in summary

    def test_get_summary_counts(self, gov: MultiUserGovernance) -> None:
        """
        Los conteos del resumen deben reflejar el estado real.
        """
        gov.add_user("admin1", Role.ADMIN)
        gov.add_user("editor1", Role.EDITOR)
        gov.add_user("viewer1", Role.VIEWER)

        summary = gov.get_summary()
        assert summary["total_users"] == 3
        assert summary["users_by_role"]["admin"] == 1
        assert summary["users_by_role"]["editor"] == 1
        assert summary["users_by_role"]["viewer"] == 1

    def test_hooks_configured_in_summary(self, gov: MultiUserGovernance) -> None:
        """
        El resumen debe reflejar si los hooks estan configurados.
        """
        summary = gov.get_summary()
        assert summary["hooks_configured"]["pre_exec"] is False
        assert summary["hooks_configured"]["post_exec"] is False
        assert summary["hooks_configured"]["on_deny"] is False

        gov.set_hooks(ExecutionHooks(
            pre_exec=lambda u, p, c: True,
        ))
        summary = gov.get_summary()
        assert summary["hooks_configured"]["pre_exec"] is True
        assert summary["hooks_configured"]["post_exec"] is False


class TestEdgeCases:
    """Casos borde del sistema de gobernanza multi-usuario."""

    def test_empty_governance_no_users(self, gov: MultiUserGovernance) -> None:
        """
        Sistema sin usuarios debe denegar todas las verificaciones.
        """
        assert gov.check_permission("anyone", "anything") is False
        assert gov.get_users() == {}
        assert gov.count_audit_entries() == 1  # La denegacion queda auditada
        assert gov.get_summary()["total_users"] == 0

    def test_get_users_returns_copy(self, gov: MultiUserGovernance) -> None:
        """
        get_users() debe retornar una copia, no el dict interno.
        """
        gov.add_user("protected", Role.ADMIN)
        users_copy = gov.get_users()
        # Mutar la copia no debe afectar el original
        users_copy.clear()
        assert len(gov.get_users()) == 1

    def test_add_user_with_metadata(self, gov: MultiUserGovernance) -> None:
        """
        Agregar usuario con metadatos debe conservarlos.
        """
        meta = {"email": "test@example.com", "department": "engineering"}
        user = gov.add_user("quinn", Role.EDITOR, metadata=meta)
        assert user.metadata["email"] == "test@example.com"
        assert user.metadata["department"] == "engineering"

    def test_get_user_permissions_for_nonexistent(
        self, gov: MultiUserGovernance
    ) -> None:
        """
        get_user_permissions() debe retornar lista vacia si no existe.
        """
        assert gov.get_user_permissions("ghost") == []

    def test_get_users_by_role_filter(self, gov_with_users: MultiUserGovernance) -> None:
        """
        get_users_by_role() debe filtrar correctamente por rol.
        """
        admins = gov_with_users.get_users_by_role(Role.ADMIN)
        assert len(admins) == 1
        assert admins[0].username == "admin1"

        editors = gov_with_users.get_users_by_role(Role.EDITOR)
        assert len(editors) == 1
        assert editors[0].username == "editor1"

        # Agregar otro admin
        gov_with_users.add_user("admin2", Role.ADMIN)
        admins = gov_with_users.get_users_by_role(Role.ADMIN)
        assert len(admins) == 2

    def test_role_enum_values(self) -> None:
        """
        Los valores del enum Role deben ser los esperados.
        """
        assert Role.ADMIN.value == "admin"
        assert Role.EDITOR.value == "editor"
        assert Role.VIEWER.value == "viewer"
        assert Role.AUDITOR.value == "auditor"
