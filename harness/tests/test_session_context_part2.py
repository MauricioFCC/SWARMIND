"""Tests for SessionContext — session state persistence and tracking."""


from __future__ import annotations

import json
from unittest.mock import MagicMock

from harness.orchestrator.session_context import SessionContext


def _found_session_data() -> dict:
    """Payload serializado que devuelve el store de prueba."""
    return {
        "session_id": "found-session",
        "original_message": "hello",
        "plan": {
            "session_id": "found-session",
            "original_message": "hello",
            "subtasks": [
                {
                    "id": "st-1",
                    "agent": "builder",
                    "description": "task",
                    "dependencies": [],
                }
            ],
        },
        "created_at": "2024-01-01T00:00:00",
        "updated_at": "2024-01-01T00:00:00",
        "completed": False,
        "messages": [],
    }


class TestSessionContextLoadFromStore:
    """Tests para _load_from_store con resultados."""

    def test_load_from_store_con_resultados(self) -> None:
        """_load_from_store devuelve sesión cuando search encuentra datos.  (línea 315)"""
        mock_store = MagicMock()
        ctx = SessionContext(vector_store=mock_store)

        # Simulamos un resultado de búsqueda válido
        data = _found_session_data()
        mock_store.search.return_value = [
            {"metadata": {"data": json.dumps(data)}, "vector": []},
        ]

        session = ctx._load_from_store("found-session")
        assert session is not None
        assert session.session_id == "found-session"
