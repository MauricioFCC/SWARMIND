"""Grafo de skills y constantes de ``token_budget_router``.

WHAT: constantes, dataclasses ``SkillNode``/``SelectionItem``/``SkillGraph`` y
construccion del grafo desde ``.opencode/skills``.
WHY: separar datos/construccion de la fachada y del ranking (SP-18).
WHERE: importado por ``token_budget_router`` y ``token_budget_ranking``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from harness.common import estimate_tokens

# ---------------------------------------------------------------------------
# Constantes (MAG)
# ---------------------------------------------------------------------------
DEFAULT_BUDGET_TOKENS = 4000
GRAPH_FILENAME = "swarmind-skills-graph.json"
_EDGE_REQUIRED_SUB_SKILL = "REQUIRED_SUB_SKILL"
_EDGE_CONFLICTS_WITH = "CONFLICTS_WITH"
_EDGE_ENHANCES = "ENHANCES"
_EDGE_TYPES = (_EDGE_REQUIRED_SUB_SKILL, _EDGE_CONFLICTS_WITH, _EDGE_ENHANCES)

# PageRank puro (stdlib)
_PR_DAMPING = 0.85
_PR_MAX_ITERATIONS = 100
_PR_CONVERGENCE_EPSILON = 1e-6

# Ponderacion del score combinado
_TFIDF_WEIGHT = 0.5
_PR_WEIGHT = 0.5

# Minimo de tokens que un nodo debe aportar para no descartarse como ruido
_MIN_NODE_TOKENS = 10

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_SKILL_REF_RE = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)+)")

@dataclass(frozen=True)
class SkillNode:
    """Nodo del grafo de conocimiento de skills.

    Attributes:
        skill_id: Identificador unico del nodo (nombre del skill).
        text: Texto indexable del skill (SKILL.min.md + frontmatter).
        tokens: Costo estimado de inyectar el skill completo.
        domain: Dominio del skill (para agrupar en el grafo).
    """

    skill_id: str
    text: str
    tokens: int
    domain: str = "general"


@dataclass(frozen=True)
class SelectionItem:
    """Item del subgrafo seleccionado (explicable por nodo).

    Attributes:
        skill_id: Identificador del skill seleccionado.
        score: Relevancia combinada (TF-IDF + PageRank normalizados).
        tokens: Tokens estimados del nodo.
        rationale: Justificacion textual de la seleccion.
    """

    skill_id: str
    score: float
    tokens: int
    rationale: str


@dataclass(frozen=True)
class SkillGraph:
    """Grafo de conocimiento de skills.

    Attributes:
        nodes: Mapa skill_id -> SkillNode.
        edges: Lista de aristas tipadas (source, target, edge_type).
    """

    nodes: dict[str, SkillNode] = field(default_factory=dict)
    edges: list[tuple[str, str, str]] = field(default_factory=list)

    def adjacency(self) -> dict[str, list[str]]:
        """Construye lista de adyacencia (source -> targets) para PageRank.

        Returns:
            Dict con una lista de vecinos por nodo presente en el grafo.
        """
        adjacency: dict[str, list[str]] = {node_id: [] for node_id in self.nodes}
        for source, target, _edge_type in self.edges:
            if source in adjacency and target in self.nodes and target != source:
                adjacency[source].append(target)
        return adjacency

    def to_dict(self) -> dict[str, object]:
        """Serializa el grafo a dict JSON portable.

        Returns:
            Dict con nodos, aristas y metadatos.
        """
        return {
            "version": 1,
            "nodes": [
                {
                    "id": node.skill_id,
                    "domain": node.domain,
                    "tokens": node.tokens,
                }
                for node in self.nodes.values()
            ],
            "edges": [
                {"source": source, "target": target, "type": edge_type}
                for source, target, edge_type in self.edges
            ],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, object]) -> SkillGraph:
        """Reconstruye un SkillGraph desde un dict JSON.

        Args:
            raw: Dict producido por ``to_dict``.

        Returns:
            SkillGraph reconstruido (sin textos, solo estructura).

        Raises:
            TypeError: Si el formato no es el esperado (faltan listas nodes/edges).
        """
        raw_nodes = raw.get("nodes")
        raw_edges = raw.get("edges")
        if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
            raise TypeError(
                "WHAT: formato de grafo invalido"
                "WHY: faltan listas 'nodes'/'edges'"
                "WHERE: SkillGraph.from_dict()"
            )
        nodes = _parse_graph_nodes(raw_nodes)
        edges = _parse_graph_edges(raw_edges)
        return cls(nodes=nodes, edges=edges)

def _parse_graph_nodes(raw_nodes: list[Any]) -> dict[str, SkillNode]:
    """Reconstruye los nodos del grafo desde la lista JSON.

    Args:
        raw_nodes: Lista de dicts de nodos del JSON.

    Returns:
        Mapa skill_id -> SkillNode (omite entradas invalidas o sin id).
    """
    nodes: dict[str, SkillNode] = {}
    for node in raw_nodes:
        if not isinstance(node, dict) or "id" not in node:
            continue
        nodes[str(node["id"])] = SkillNode(
            skill_id=str(node["id"]),
            text="",
            tokens=int(node.get("tokens", 0)),
            domain=str(node.get("domain", "general")),
        )
    return nodes


def _parse_graph_edges(raw_edges: list[Any]) -> list[tuple[str, str, str]]:
    """Reconstruye las aristas del grafo desde la lista JSON.

    Args:
        raw_edges: Lista de dicts de aristas del JSON.

    Returns:
        Lista de aristas (source, target, edge_type).
    """
    edges: list[tuple[str, str, str]] = []
    for edge in raw_edges:
        if not isinstance(edge, dict):
            continue
        edge_type = str(edge.get("type", _EDGE_ENHANCES))
        if edge_type not in _EDGE_TYPES:
            edge_type = _EDGE_ENHANCES
        edges.append((str(edge["source"]), str(edge["target"]), edge_type))
    return edges


def _skill_text(skill_dir: Path, fallback_text: str | None = None) -> str:
    """Compone el texto indexable de un skill (min.md + frontmatter).

    Args:
        skill_dir: Directorio del skill.
        fallback_text: Contenido de ``SKILL.md`` ya leido por el llamador,
            para no volver a tocar disco si no existe ``SKILL.min.md``.

    Returns:
        Texto combinado para TF-IDF (SKILL.min.md si existe, si no SKILL.md).
    """
    min_path = skill_dir / "SKILL.min.md"
    if min_path.exists():
        return min_path.read_text(encoding="utf-8", errors="replace")
    if fallback_text is not None:
        return fallback_text
    full_path = skill_dir / "SKILL.md"
    return full_path.read_text(encoding="utf-8", errors="replace") if full_path.exists() else ""


def _skill_domain(skill_dir: Path, text: str | None = None) -> str:
    """Extrae el dominio del frontmatter del skill.

    Args:
        skill_dir: Directorio del skill.
        text: Contenido de ``SKILL.md`` ya leido; si es None se lee aqui.

    Returns:
        Dominio declarado o 'general'.
    """
    if text is None:
        fm_path = skill_dir / "SKILL.md"
        if not fm_path.exists():
            return "general"
        text = fm_path.read_text(encoding="utf-8", errors="replace")
    match = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return "general"
    for line in match.group(1).splitlines():
        if line.startswith("domain:"):
            return line.partition(":")[2].strip().strip('"').strip("'") or "general"
    return "general"


def _edges_from_text(
    skill_dir: Path, skill_id: str, text: str | None = None
) -> list[tuple[str, str, str]]:
    """Deriva aristas ENHANCES al detectar menciones de otros skills.

    Args:
        skill_dir: Directorio del skill.
        skill_id: Nombre del skill fuente.
        text: Texto ya leido del skill; si es None se lee aqui.

    Returns:
        Aristas (source, target, ENHANCES) para skills mencionados.
    """
    if text is None:
        text = _skill_text(skill_dir)
    mentioned = {name for name in _SKILL_REF_RE.findall(text) if name != skill_id}
    return [(skill_id, name, _EDGE_ENHANCES) for name in sorted(mentioned)]


def _add_skill_to_graph(
    skill_dir: Path, nodes: dict[str, SkillNode],
    edges: list[tuple[str, str, str]],
) -> None:
    """Lee un directorio de skill y agrega su nodo y aristas derivadas.

    Args:
        skill_dir: Directorio de un skill.
        nodes: Mapa skill_id -> SkillNode a poblar.
        edges: Lista de aristas a extender.
    """
    full_path = skill_dir / "SKILL.md"
    full_text = (
        full_path.read_text(encoding="utf-8", errors="replace")
        if full_path.exists()
        else ""
    )
    text = _skill_text(skill_dir, fallback_text=full_text)
    if not text:
        return
    skill_id = skill_dir.name
    nodes[skill_id] = SkillNode(
        skill_id=skill_id, text=text,
        tokens=max(_MIN_NODE_TOKENS, estimate_tokens(text)),
        domain=_skill_domain(skill_dir, text=full_text or None),
    )
    edges.extend(_edges_from_text(skill_dir, skill_id, text=text))


def build_skill_graph(skills_dir: Path) -> SkillGraph:
    """Construye el grafo de conocimiento desde el directorio de skills.

    Args:
        skills_dir: Directorio raiz de skills (.opencode/skills).

    Returns:
        SkillGraph con un nodo por skill y aristas derivadas.

    Raises:
        ValueError: Si el directorio no existe.
    """
    if not skills_dir.is_dir():
        raise ValueError(
            f"WHAT: directorio de skills inexistente: {skills_dir}"
            f"WHY: no se puede construir el grafo sin nodos"
            f"WHERE: build_skill_graph()"
        )
    nodes: dict[str, SkillNode] = {}
    edges: list[tuple[str, str, str]] = []
    for skill_dir in sorted(skills_dir.iterdir()):
        if not skill_dir.is_dir() or skill_dir.name.startswith("_"):
            continue
        _add_skill_to_graph(skill_dir, nodes, edges)
    return SkillGraph(nodes=nodes, edges=edges)
