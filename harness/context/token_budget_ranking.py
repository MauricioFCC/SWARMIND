"""Ranking TF-IDF + PageRank puro de ``token_budget_router``.

WHAT: tokenizacion, IDF, similitud coseno TF-IDF, PageRank y normalizacion.
WHY: separar el ranking determinista de la fachada sin ciclos de imports.
WHERE: importado por ``token_budget_router``.
"""

from __future__ import annotations

import math
from collections import Counter

from harness.context.token_budget_graph import (
    _PR_CONVERGENCE_EPSILON,
    _PR_DAMPING,
    _PR_MAX_ITERATIONS,
    _TOKEN_RE,
)


def _tokenize(text: str) -> list[str]:
    """Tokeniza texto en minusculas (palabras alfanumericas).

    Args:
        text: Texto a tokenizar.

    Returns:
        Lista de tokens.
    """
    return _TOKEN_RE.findall(text.lower())


def _compute_idf(docs: list[list[str]]) -> dict[str, float]:
    """Calcula IDF (inverse document frequency) sobre el corpus.

    Args:
        docs: Lista de documentos tokenizados.

    Returns:
        Dict termino -> IDF (log suavizado).
    """
    doc_count = max(1, len(docs))
    df: Counter[str] = Counter()
    for doc in docs:
        df.update(set(doc))
    return {
        term: math.log((1 + doc_count) / (1 + freq)) + 1.0
        for term, freq in df.items()
    }


def _tfidf_doc_norms(doc_tfs: list[Counter[str]], idf: dict[str, float]) -> list[float]:
    """Calcula las normas TF-IDF de cada documento.

    Args:
        doc_tfs: Frecuencias de terminos por documento.
        idf: IDF por termino.

    Returns:
        Lista de normas L2 por documento.
    """
    return [
        math.sqrt(sum((tf[term] * idf.get(term, 0.0)) ** 2 for term in tf))
        for tf in doc_tfs
    ]


def _cosine_scores(
    query_vec: dict[str, float], query_norm: float,
    doc_tfs: list[Counter[str]], doc_norms: list[float], idf: dict[str, float],
) -> list[float]:
    """Calcula la similitud coseno TF-IDF entre query y documentos.

    Args:
        query_vec: Vector TF-IDF de la query.
        query_norm: Norma L2 del vector query.
        doc_tfs: Frecuencias de terminos por documento.
        doc_norms: Normas L2 por documento.
        idf: IDF por termino.

    Returns:
        Score de similitud por documento.
    """
    scores: list[float] = []
    for doc_tf, doc_norm in zip(doc_tfs, doc_norms):
        dot = sum(
            query_vec[term] * doc_tf[term] * idf.get(term, 0.0)
            for term in query_vec
            if term in doc_tf
        )
        denom = max(query_norm * doc_norm, 1e-9)
        scores.append(dot / denom)
    return scores


def _tfidf_scores(
    query: list[str], docs: list[list[str]], *, idf: dict[str, float] | None = None,
    doc_tfs: list[Counter[str]] | None = None,
    doc_norms: list[float] | None = None,
) -> list[float]:
    """Puntua cada documento por similitud coseno TF-IDF con la query.

    Args:
        query: Query tokenizada.
        docs: Documentos tokenizados del corpus.
        idf: IDF precomputado; si es None se calcula sobre ``docs``.
        doc_tfs: Frecuencias por documento precomputadas.
        doc_norms: Normas TF-IDF por documento precomputadas.

    Returns:
        Score TF-IDF por documento (0 si sin coincidencia).
    """
    if idf is None:
        idf = _compute_idf(docs)
    if doc_tfs is None:
        doc_tfs = [Counter(doc) for doc in docs]
    if doc_norms is None:
        doc_norms = _tfidf_doc_norms(doc_tfs, idf)
    query_tf = Counter(query)
    query_vec = {term: query_tf[term] * idf.get(term, 0.0) for term in query_tf}
    query_norm = math.sqrt(sum(value * value for value in query_vec.values()))
    return _cosine_scores(query_vec, query_norm, doc_tfs, doc_norms, idf)


def _reverse_graph(
    adjacency: dict[str, list[str]], nodes: list[str]
) -> tuple[dict[str, int], dict[str, list[str]]]:
    """Construye grados de salida y adyacencia inversa del grafo.

    Args:
        adjacency: Lista de adyacencia source -> targets.
        nodes: Nodos presentes en el grafo.

    Returns:
        Tupla (out_degree, reverse) indexados por nodo.
    """
    out_degree = {node_id: len(adjacency.get(node_id) or ()) for node_id in nodes}
    reverse: dict[str, list[str]] = {node_id: [] for node_id in nodes}
    for source, targets in adjacency.items():
        if source not in reverse:
            continue
        for target in set(targets):
            if target in reverse:
                reverse[target].append(source)
    return out_degree, reverse


def _pagerank_iteration(
    nodes: list[str], size: int, ranks: dict[str, float],
    out_degree: dict[str, int], reverse: dict[str, list[str]],
) -> dict[str, float]:
    """Ejecuta una iteracion de PageRank sobre el grafo.

    Args:
        nodes: Nodos presentes en el grafo.
        size: Numero de nodos.
        ranks: PageRank de la iteracion anterior.
        out_degree: Grado de salida por nodo.
        reverse: Adyacencia inversa por nodo.

    Returns:
        Nuevo mapa nodo -> PageRank.
    """
    dangling = sum(ranks[node_id] for node_id in nodes if out_degree[node_id] == 0)
    new_ranks: dict[str, float] = {}
    for node_id in nodes:
        incoming = sum(
            ranks[source] / max(1, out_degree[source])
            for source in reverse[node_id]
        )
        new_ranks[node_id] = (
            (1 - _PR_DAMPING) / size
            + _PR_DAMPING * (incoming + dangling / size)
        )
    return new_ranks


def _pagerank(adjacency: dict[str, list[str]]) -> dict[str, float]:
    """PageRank estructural puro (power iteration, stdlib).

    Construye la adyacencia inversa una sola vez: el coste por iteracion baja
    de O(n·e) a O(n+e).

    Args:
        adjacency: Lista de adyacencia source -> targets.

    Returns:
        Dict nodo -> PageRank normalizado (suma = 1).
    """
    nodes = list(adjacency)
    size = len(nodes)
    if size == 0:
        return {}
    out_degree, reverse = _reverse_graph(adjacency, nodes)
    ranks = {node_id: 1.0 / size for node_id in nodes}
    for _ in range(_PR_MAX_ITERATIONS):
        new_ranks = _pagerank_iteration(nodes, size, ranks, out_degree, reverse)
        delta = sum(abs(new_ranks[n] - ranks[n]) for n in nodes)
        ranks = new_ranks
        if delta < _PR_CONVERGENCE_EPSILON:
            break
    return ranks


def _normalize(scores: dict[str, float]) -> dict[str, float]:
    """Normaliza scores al rango [0, 1] por maximo.

    Args:
        scores: Dict nodo -> score bruto.

    Returns:
        Dict nodo -> score normalizado (0 si todos son 0).
    """
    max_value = max(scores.values(), default=0.0)
    if max_value <= 0.0:
        return {node_id: 0.0 for node_id in scores}
    return {node_id: value / max_value for node_id, value in scores.items()}
