"""Agent Builder — Construye agentes que funcionan, elimina el resto.

Observa la cognition store (asi_cognition_store) buscando patrones de tareas
exitosas. Cuando un tipo de tarea se repite N veces con alta puntuacion,
genera un perfil de agente especializado en .opencode/agents/auto/.

Si un agente generado no se usa en 30 dias o tiene baja puntuacion,
se elimina automaticamente.

MENOS CODIGO: elimina la necesidad de mantener 21+ profiles a mano.
El sistema descubre y construye solo los agentes que realmente se usan.
"""


from __future__ import annotations

import logging
import os  # noqa: F401
import re  # noqa: F401
from datetime import UTC, datetime, timedelta  # noqa: F401
from pathlib import Path
from typing import Any, ClassVar  # noqa: F401

import numpy as np  # noqa: F401
import yaml  # noqa: F401

from harness.evolve_loop.agent_builder_builder import _AgentBuilderMixin
from harness.evolve_loop.agent_builder_pruner import _AgentPrunerMixin
from harness.evolve_loop.agent_builder_support import (  # noqa: F401
    AGENT_WORKSPACE_COLLECTION,
    AUTO_AGENTS_DIR,
    COGNITION_COLLECTION,
    EMBEDDING_DIM,
    MAX_AGENT_AGE_DAYS,
    MIN_AVG_SCORE,
    MIN_SUCCESSFUL_TASKS,
    SCORE_WINDOW_DAYS,
    _decode_metadata,
    _extract_tags_and_triggers,
    _is_outside_window,
    _render_profile,
    _render_profile_header,
    _summarize_usage,
    _time_since_last_use,
)
from harness.memory_rag.lance_vector_store import LanceVectorStore

logger = logging.getLogger(__name__)


class AgentBuilder(_AgentBuilderMixin):
    """
    Construye agentes especializados desde patrones de tareas exitosas.
    
    Flujo:
      1. Escanea asi_cognition_store buscando lessons agrupables por dominio
      2. Si hay MIN_SUCCESSFUL_TASKS lessons en un dominio con score > MIN_AVG_SCORE
      3. Genera un perfil .md en .opencode/agents/auto/{slug}.md
      4. El agente es auto-descubierto por agent_discovery.py en el proximo ciclo
    """

    def __init__(self, vector_store: LanceVectorStore | None = None):
        self._store = vector_store or LanceVectorStore()
        self._stats: dict[str, Any] = {
            "agents_created": 0,
            "candidates_found": 0,
            "errors": 0,
        }

    def _agents_dir(self) -> Path:
        """Directorio de perfiles auto-generados (resuelto en esta fachada)."""
        return AUTO_AGENTS_DIR

    def _embedding_dim(self) -> int:
        """Dimension de embedding usada por el store (resuelta en esta fachada)."""
        return EMBEDDING_DIM


class AgentPruner(_AgentPrunerMixin):
    """
    Elimina agentes que no funcionan.
    
    Criterios de eliminacion:
      - No usado en MAX_AGENT_AGE_DAYS dias (sin entradas en agent_workspace_logs)
      - Puntuacion promedio baja (< MIN_AVG_SCORE)
      - Es un agente auto-generado (en .opencode/agents/auto/)
    
    Los 5 roles universales NUNCA se eliminan.
    """

    def __init__(self, vector_store: LanceVectorStore | None = None):
        self._store = vector_store or LanceVectorStore()
        self._stats: dict[str, Any] = {
            "pruned": 0,
            "protected": 0,
            "errors": 0,
        }

    @staticmethod
    def _list_auto_agents() -> list[Path] | None:
        """Lista los agentes auto-generados o None si no hay nada que podar.

        Returns:
            Lista ordenada de archivos .md, o None si el directorio no
            existe o esta vacio.
        """
        auto_dir = AUTO_AGENTS_DIR
        if not auto_dir.exists():
            logger.info("No auto agents directory: %s", auto_dir)
            return None
        auto_agents = sorted(auto_dir.glob("*.md"))
        if not auto_agents:
            logger.info("No auto-generated agents to prune.")
            return None
        return auto_agents

    def _embedding_dim(self) -> int:
        """Dimension de embedding usada por el store (resuelta en esta fachada)."""
        return EMBEDDING_DIM


def run_agent_evolution(dry_run: bool = False) -> dict[str, Any]:
    """
    Ejecuta el ciclo completo de evolucion de agentes:
    1. Construye nuevos agentes desde cognition store
    2. Elimina agentes que no funcionan
    
    Args:
        dry_run: Si True, no hace cambios.
    
    Returns:
        Dict con estadisticas de build y prune.
    """
    store = LanceVectorStore()
    builder = AgentBuilder(vector_store=store)
    pruner = AgentPruner(vector_store=store)

    built = builder.build_agents_from_cognition()
    pruned = pruner.prune_underperforming(dry_run=dry_run)

    return {
        "built": built,
        "pruned": pruned,
        "builder_stats": builder.get_stats(),
        "pruner_stats": pruner.get_stats(),
    }
