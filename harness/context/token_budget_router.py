"""token_budget_router.py — Navegacion de grafo consciente del presupuesto (ADR-0048).

Implementa la metodologia ``slurp`` adaptada a SWARMIND: puntua los nodos
del grafo de conocimiento de skills con TF-IDF + PageRank estructural
(cero llamadas LLM en el ranking) y selecciona un subgrafo optimo que
nunca exceda un presupuesto de tokens estricto.

El grafo de skills se serializa en ``swarmind-skills-graph.json`` con
nodos (skills) y aristas tipadas: ``REQUIRED_SUB_SKILL``, ``CONFLICTS_WITH``
y ``ENHANCES``. La divulgacion progresiva inyecta el cuerpo completo del
skill (``--inject-spec``) solo si el nodo supera un umbral de relevancia
y el presupuesto lo permite.

Uso (CLI):
    python -m harness.context.token_budget_router --query "auditoria de seguridad" --budget 4000
    python -m harness.context.token_budget_router --build-graph --output swarmind-skills-graph.json

Referencia: CarlosVallejoRuiz/slurp — ahorros medios 93.3% (hasta 97.1%).
"""


from __future__ import annotations

import argparse
import json
import math
import re  # noqa: F401
from collections import Counter
from collections.abc import Callable
from dataclasses import (
    dataclass,  # noqa: F401
    field,  # noqa: F401
)
from pathlib import Path

from harness.common import estimate_tokens
from harness.context.token_budget_graph import (  # noqa: F401
    _EDGE_CONFLICTS_WITH,
    _EDGE_ENHANCES,
    _EDGE_REQUIRED_SUB_SKILL,
    _EDGE_TYPES,
    _MIN_NODE_TOKENS,
    _PR_CONVERGENCE_EPSILON,
    _PR_DAMPING,
    _PR_MAX_ITERATIONS,
    _PR_WEIGHT,
    _SKILL_REF_RE,
    _TFIDF_WEIGHT,
    _TOKEN_RE,
    DEFAULT_BUDGET_TOKENS,
    GRAPH_FILENAME,
    SelectionItem,
    SkillGraph,
    SkillNode,
    _edges_from_text,
    _skill_domain,
    _skill_text,
    build_skill_graph,
)
from harness.context.token_budget_ranking import (
    _compute_idf,
    _normalize,
    _pagerank,
    _tfidf_scores,
    _tokenize,
)


def _validate_budget(budget_tokens: int) -> None:
    """Valida que el presupuesto de tokens sea positivo.

    Args:
        budget_tokens: Presupuesto solicitado.

    Raises:
        ValueError: Si el presupuesto no es positivo.
    """
    if budget_tokens <= 0:
        raise ValueError(
            f"WHAT: presupuesto invalido: {budget_tokens}"
            f"WHY: debe ser un entero positivo"
            f"WHERE: TokenBudgetRouter.select()"
        )


def _group_candidates(
    node_id: str, adjacency: dict[str, list[str]], visited: set[str]
) -> list[str]:
    """Construye [nodo] + vecinos directos no visitados.

    Args:
        node_id: Nodo principal.
        adjacency: Lista de adyacencia del grafo.
        visited: Nodos ya seleccionados.

    Returns:
        Lista de candidatos en orden (nodo primero, luego vecinos).
    """
    return [node_id] + [
        neighbor for neighbor in adjacency.get(node_id, [])
        if neighbor not in visited
    ]


def _build_selection_item(
    candidate: str, score: float, node: SkillNode, adjacency: dict[str, list[str]]
) -> SelectionItem:
    """Construye un SelectionItem explicable para un nodo candidato.

    Args:
        candidate: Identificador del nodo seleccionado.
        score: Score combinado del nodo.
        node: Nodo del grafo con tokens.
        adjacency: Lista de adyacencia del grafo.

    Returns:
        SelectionItem con rationale de score, tokens y vecinos.
    """
    neighbors = len(adjacency.get(candidate, []))
    rationale = f"score={score:.3f} tokens={node.tokens} vecinos={neighbors}"
    return SelectionItem(
        skill_id=candidate, score=score,
        tokens=node.tokens, rationale=rationale,
    )


def _greedy_select(graph: SkillGraph, scores: dict[str, float], budget_tokens: int) -> list[SelectionItem]:
    """Selecciona nodos greedy (con vecinos directos) bajo presupuesto.

    Args:
        graph: Grafo de skills con nodos y adyacencia.
        scores: Score por nodo ordenable.
        budget_tokens: Presupuesto estricto de tokens.

    Returns:
        Lista de SelectionItem seleccionados (sin ordenar).
    """
    adjacency = graph.adjacency()
    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    selected: list[SelectionItem] = []
    used = 0
    visited: set[str] = set()
    for node_id, score in ordered:
        if node_id in visited:
            continue
        for candidate in _group_candidates(node_id, adjacency, visited):
            if candidate in visited:
                continue
            node = graph.nodes[candidate]
            if used + node.tokens > budget_tokens:
                continue
            selected.append(_build_selection_item(candidate, score, node, adjacency))
            used += node.tokens
            visited.add(candidate)
    return selected


class TokenBudgetRouter:
    """Router de contexto que selecciona un subgrafo bajo presupuesto.

    Args:
        graph: Grafo de conocimiento de skills.
        token_estimator: Funcion de estimacion de tokens (SSOT common).
    """

    def __init__(
        self,
        graph: SkillGraph,
        token_estimator: Callable[..., int] = estimate_tokens,
    ) -> None:
        self._graph = graph
        self._token_estimator = token_estimator
        self._node_ids = list(graph.nodes)
        self._doc_tokens = [
            _tokenize(graph.nodes[node_id].text) for node_id in self._node_ids
        ]
        self._idf = _compute_idf(self._doc_tokens)
        self._doc_tfs = [Counter(doc) for doc in self._doc_tokens]
        self._doc_norms = [
            math.sqrt(
                sum(
                    (tf[term] * self._idf.get(term, 0.0)) ** 2
                    for term in tf
                )
            )
            for tf in self._doc_tfs
        ]
        self._pagerank = _pagerank(graph.adjacency())

    def rank(self, query: str) -> dict[str, float]:
        """Puntua todos los nodos por relevancia combinada.

        Args:
            query: Consulta del usuario.

        Returns:
            Dict skill_id -> score combinado normalizado [0, 1].
        """
        if not self._node_ids:
            return {}
        tfidf = _tfidf_scores(
            _tokenize(query),
            self._doc_tokens,
            idf=self._idf,
            doc_tfs=self._doc_tfs,
            doc_norms=self._doc_norms,
        )
        combined = {
            node_id: (
                _TFIDF_WEIGHT * tfidf[idx]
                + _PR_WEIGHT * self._pagerank.get(node_id, 0.0)
            )
            for idx, node_id in enumerate(self._node_ids)
        }
        return _normalize(combined)

    def select(self, query: str, budget_tokens: int = DEFAULT_BUDGET_TOKENS) -> list[SelectionItem]:
        """Selecciona el subgrafo optimo sin exceder el presupuesto.

        Algoritmo greedy (patron slurp): ordena nodos por score combinado
        descendente y los añade (con sus vecinos directos) mientras la
        estimacion acumulada no supere el presupuesto.

        Args:
            query: Consulta del usuario.
            budget_tokens: Presupuesto estricto de tokens (default 4000).

        Returns:
            Lista de SelectionItem ordenada por score (invariante: la suma
            de tokens nunca excede budget_tokens).

        Raises:
            ValueError: Si el presupuesto no es positivo.
        """
        _validate_budget(budget_tokens)
        scores = self.rank(query)
        if not scores:
            return []
        selected = _greedy_select(self._graph, scores, budget_tokens)
        return sorted(selected, key=lambda item: item.score, reverse=True)

    def save_graph(self, output_path: Path) -> None:
        """Persiste el grafo como JSON portable.

        Args:
            output_path: Ruta de salida (swarmind-skills-graph.json).
        """
        output_path.write_text(
            json.dumps(self._graph.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )


def _cli() -> None:
    """CLI principal del router de presupuesto de tokens."""
    parser = argparse.ArgumentParser(
        description="Router de contexto con presupuesto de tokens (ADR-0048, metodologia slurp)"
    )
    parser.add_argument("--query", type=str, default="", help="Consulta del usuario")
    parser.add_argument("--budget", type=int, default=DEFAULT_BUDGET_TOKENS,
                        help="Presupuesto estricto de tokens")
    parser.add_argument("--build-graph", action="store_true",
                        help="Construye y guarda swarmind-skills-graph.json")
    parser.add_argument("--skills-dir", type=Path,
                        default=Path(".opencode/skills"),
                        help="Directorio raiz de skills")
    parser.add_argument("--output", type=Path, default=Path(GRAPH_FILENAME),
                        help="Ruta del grafo JSON de salida")
    args = parser.parse_args()

    graph = build_skill_graph(args.skills_dir)
    if args.build_graph:
        router = TokenBudgetRouter(graph)
        router.save_graph(args.output)
        print(f"Grafo guardado: {args.output} ({len(graph.nodes)} nodos, {len(graph.edges)} aristas)")
        return
    router = TokenBudgetRouter(graph)
    selected = router.select(args.query, args.budget)
    total = sum(item.tokens for item in selected)
    print(f"Query: {args.query!r} | Presupuesto: {args.budget} | Seleccion: {len(selected)} skills | Tokens: {total}")
    for item in selected:
        print(f"  - {item.skill_id:<24} score={item.score:.3f} tokens={item.tokens} [{item.rationale}]")


if __name__ == "__main__":
    _cli()
