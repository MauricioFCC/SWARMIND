"""Factory types - Enums, dataclasses and simulation functions.

SP-18: fachada que re-exporta la API publica e historica de los submodulos
``factory_types_models`` (enums/dataclasses/constantes) y
``factory_types_sim`` (simuladores de capas del pipeline AIFactory).
"""
from __future__ import annotations

import enum  # noqa: F401
import logging
import time  # noqa: F401
import uuid  # noqa: F401
from dataclasses import dataclass, field  # noqa: F401
from typing import Any  # noqa: F401

from .factory_types_models import (
    EVAL_COHERENCE_MIN,
    EVAL_FACTUALITY_MIN,
    EVAL_PASS_THRESHOLD,
    EvalReport,
    FactoryConfig,
    FactoryResult,
    FactoryStatus,
    LayerTrace,
    LayerType,
)
from .factory_types_sim import (
    _simulate_agent_execution,
    _simulate_evals,
    _simulate_guardrail,
    _simulate_llm_call,
    _simulate_mcp_call,
    _simulate_rag_retrieval,
)

logger = logging.getLogger(__name__)

#: Re-export explicito de la API historica (mypy no infiere re-exports).
__all__ = [
    "EVAL_COHERENCE_MIN",
    "EVAL_FACTUALITY_MIN",
    "EVAL_PASS_THRESHOLD",
    "EvalReport",
    "FactoryConfig",
    "FactoryResult",
    "FactoryStatus",
    "LayerTrace",
    "LayerType",
    "_simulate_agent_execution",
    "_simulate_evals",
    "_simulate_guardrail",
    "_simulate_llm_call",
    "_simulate_mcp_call",
    "_simulate_rag_retrieval",
]
