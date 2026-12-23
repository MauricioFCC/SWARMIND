"""DSL de factores de alpha (spec frontera 11.16 — Hubble + AlphaAgent + AlphaMCTS).

WHAT: lenguaje de operadores tipado + AST inmutable + evaluador numpy TOTAL
sobre paneles (T, N), con los gates estructurales de la frontera:

- **Hubble** (arXiv 2604.09601): el LLM NUNCA emite code libre — genera JSON
  que se reconstruye como AST validado (`parse_expr`, sandbox) y el
  evaluador es total: ceros, negativos, NaN y division por cero producen
  NaN, jamas excepciones ("zero runtime crashes": 104 candidatos, 0 crashes
  en el paper).
- **AlphaAgent** (arXiv 2502.16789, KDD'25): complejidad por conteo de
  nodos (`MAX_NODES=32`) y originalidad por similitud de subarboles
  (`subtree_similarity`: Jaccard sobre multiconjuntos de formulas canonicas
  de subtrees — simplificacion determinista del subtree isomorphism).
- **AlphaMCTS** (arXiv 2505.11122): Frequent Subtree Avoidance — genes
  abstractos con `abstract_gene` (ventanas -> "t" via Abs(.)) y conjunto
  prohibido top-k (`forbidden_genes`) que `violates_fsa` detecta.

WHY: sin DSL validado la mineria depende de exec de codigo LLM (crashes +
RCE); sin gates estructurales la exploracion colapsa en motifs crowded
(alpha decay medido en los 5 papers).

WHERE: ``harness/alpha_mining/factor_dsl.py`` (nucleo de mining_loop).
"""
from __future__ import annotations

from collections import Counter  # noqa: F401
from collections.abc import Mapping, Sequence  # noqa: F401
from dataclasses import dataclass  # noqa: F401
from enum import Enum  # noqa: F401
from typing import Any  # noqa: F401

import numpy as np  # noqa: F401
from numpy.typing import NDArray  # noqa: F401

from .factor_dsl_eval import (  # noqa: F401
    _apply_op,
    _cs_rank,
    _delta,
    _rolling,
    _scale,
    _std_roll,
    _zscore,
    evaluate,
)
from .factor_dsl_types import (  # noqa: F401
    _ARITY,
    _WINDOWED,
    EPS,
    MAX_NODES,
    MAX_WINDOW,
    MIN_WINDOW,
    Expr,
    Field,
    Operator,
    _subtree_genes,
    abstract_gene,
    complexity,
    forbidden_genes,
    parse_expr,
    subtree_similarity,
    to_dict,
    to_formula,
    validate_expr,
    violates_fsa,
)
from .rolling_rank import ts_corr as _ts_corr  # noqa: F401
from .rolling_rank import ts_rank as _ts_rank  # noqa: F401

__all__ = [
    "EPS",
    "MAX_NODES",
    "MAX_WINDOW",
    "MIN_WINDOW",
    "Expr",
    "Field",
    "Operator",
    "abstract_gene",
    "complexity",
    "evaluate",
    "forbidden_genes",
    "parse_expr",
    "subtree_similarity",
    "to_dict",
    "to_formula",
    "validate_expr",
    "violates_fsa",
]
