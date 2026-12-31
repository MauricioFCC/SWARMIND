"""Tests para Knowledge Graph — memoria asociativa local-first."""
from __future__ import annotations

from pathlib import Path

import pytest

from harness.memory_rag.knowledge_graph import KnowledgeGraph


@pytest.fixture
def kg() -> KnowledgeGraph:
    """KnowledgeGraph en memoria."""
    return KnowledgeGraph()


class TestInit:
    """Inicializacion del grafo."""

    def test_empty_graph(self, kg: KnowledgeGraph) -> None:
        """Grafo vacio debe tener 0 nodos."""
        stats = kg.get_stats()
        assert stats["nodes"] == 0
        assert stats["edges"] == 0

    def test_add_node(self, kg: KnowledgeGraph) -> None:
        """Agregar nodo debe incrementar contador."""
        kg.add_node("skill:test", "skill")
        assert kg.get_stats()["nodes"] == 1

    def test_remove_node_elimina_aristas(self, kg: KnowledgeGraph) -> None:
        """Eliminar un nodo lo saca del grafo junto con sus aristas (AC-MC3)."""
        kg.connect("catalog:x", "concept:y", "about")
        assert kg.remove_node("catalog:x") is True
        assert kg.get_stats()["nodes"] == 1
        assert kg.get_stats()["edges"] == 0
        assert kg.remove_node("catalog:x") is False


class TestConnect:
    """Conexion entre nodos."""

    def test_connect_two_nodes(self, kg: KnowledgeGraph) -> None:
        """Conectar dos nodos debe crear arista."""
        kg.connect("agent:builder", "skill:rust", "uses")
        stats = kg.get_stats()
        assert stats["nodes"] == 2
        assert stats["edges"] == 1

    def test_connect_auto_creates_nodes(self, kg: KnowledgeGraph) -> None:
        """Conectar debe auto-crear nodos si no existen."""
        kg.connect("skill:new-one", "skill:other", "related")
        assert kg.get_stats()["nodes"] == 2

    def test_connect_idempotente_por_relacion(self, kg: KnowledgeGraph) -> None:
        """Reconectar la misma relacion no duplica aristas (update correctness)."""
        kg.connect("catalog:x", "concept:y", "about")
        kg.connect("catalog:x", "concept:y", "about")
        assert kg.get_stats()["edges"] == 1
        kg.connect("catalog:x", "concept:y", "related_to")
        assert kg.get_stats()["edges"] == 2


class TestQuery:
    """Consulta al grafo."""

    def test_query_direct(self, kg: KnowledgeGraph) -> None:
        """Consulta directa debe retornar vecinos."""
        kg.connect("agent:builder", "skill:a", "uses")
        kg.connect("agent:builder", "skill:b", "uses")
        results = kg.query("agent:builder", relation="uses")
        assert len(results) == 2

    def test_query_with_type_filter(self, kg: KnowledgeGraph) -> None:
        """Filtrar por tipo de nodo."""
        kg.connect("agent:builder", "skill:a", "uses")
        kg.connect("agent:builder", "skill:b", "uses")
        results = kg.query("agent:builder", node_type="skill")
        assert len(results) == 2

    def test_query_no_results(self, kg: KnowledgeGraph) -> None:
        """Nodo inexistente debe retornar lista vacia."""
        assert kg.query("nonexistent") == []

    def test_query_reverse(self, kg: KnowledgeGraph) -> None:
        """Busqueda reversa encuentra quien apunta al nodo (aristas entrantes)."""
        kg.connect("agent:builder", "skill:rust", "uses")
        results = kg.query("skill:rust", reverse=True)
        assert [r["node"] for r in results] == ["agent:builder"]

    def test_neighbors_directions(self, kg: KnowledgeGraph) -> None:
        """``neighbors`` devuelve salientes o entrantes segun ``reverse``."""
        kg.connect("a:x", "b:y", "uses")
        assert kg.neighbors("a:x") == ["b:y"]
        assert kg.neighbors("b:y", reverse=True) == ["a:x"]
        assert kg.neighbors("missing") == []


class TestBiTemporal:
    """Aristas con validez temporal e historial de supersesion."""

    def test_connect_guarda_validez(self, kg: KnowledgeGraph) -> None:
        """Toda arista nace con valid_from y valid_until abierto."""
        kg.connect("a:x", "b:y", "uses")
        edge = next(iter(kg._graph["a:x"]["b:y"].values()))
        assert edge["valid_from"]
        assert edge["valid_until"] is None

    def test_invalidar_excluye_de_query_y_neighbors(self, kg: KnowledgeGraph) -> None:
        """Una arista vencida no se sirve, pero permanece como historial."""
        kg.connect("a:x", "b:y", "uses")
        assert kg.invalidate_edge("a:x", "b:y", "uses") is True
        assert kg.query("a:x") == []
        assert kg.neighbors("a:x") == []
        assert kg.get_stats()["edges"] == 1
        assert kg.invalidate_edge("a:x", "b:y", "uses") is False

    def test_reconectar_tras_invalidar_crea_arista_activa(
        self, kg: KnowledgeGraph
    ) -> None:
        """Reconectar tras superseder crea arista nueva sin duplicar activas."""
        kg.connect("a:x", "b:y", "uses")
        assert kg.invalidate_edge("a:x", "b:y", "uses") is True
        kg.connect("a:x", "b:y", "uses")
        assert len(kg.query("a:x")) == 1
        assert kg.get_stats()["edges"] == 2
        kg.connect("a:x", "b:y", "uses")
        assert kg.get_stats()["edges"] == 2

    def test_supersede_outgoing_y_persistencia(
        self, kg: KnowledgeGraph, tmp_path: Path
    ) -> None:
        """supersede_outgoing invalida y la validez sobrevive save/load."""
        kg.connect("a:x", "c:z", "about")
        kg.connect("a:x", "d:w", "related_to")
        assert kg.supersede_outgoing("a:x", relation="about") == 1
        assert kg.neighbors("a:x") == ["d:w"]
        p = tmp_path / "kg_temporal.json"
        kg.save(p)
        kg2 = KnowledgeGraph(path=p)
        assert kg2.query("a:x") == [r for r in kg2.query("a:x") if r["node"] == "d:w"]
        edge = next(iter(kg2._graph["a:x"]["c:z"].values()))
        assert edge["valid_until"] and edge["superseded_at"]
        assert kg.find_path("a:x", "c:z") == []


class TestFindPath:
    """Busqueda de caminos."""

    def test_direct_path(self, kg: KnowledgeGraph) -> None:
        """Camino directo entre dos nodos."""
        kg.connect("agent:builder", "skill:rust", "uses")
        paths = kg.find_path("agent:builder", "skill:rust")
        assert len(paths) >= 1

    def test_no_path(self, kg: KnowledgeGraph) -> None:
        """Sin camino debe retornar lista vacia."""
        kg.add_node("node:a")
        kg.add_node("node:z")
        paths = kg.find_path("node:a", "node:z")
        assert len(paths) == 0


class TestPersistence:
    """Persistencia a JSON."""

    def test_save_and_load(self, kg: KnowledgeGraph, tmp_path: Path) -> None:
        """Guardar y cargar debe preservar nodos."""
        kg.connect("agent:builder", "skill:rust", "uses")
        kg.connect("agent:scientist", "skill:python", "uses")
        p = tmp_path / "kg.json"
        kg.save(p)
        
        kg2 = KnowledgeGraph(path=p)
        assert kg2.get_stats()["nodes"] == 4
        assert kg2.get_stats()["edges"] == 2

    def test_load_nonexistent(self) -> None:
        """Cargar archivo inexistente debe retornar False."""
        kg = KnowledgeGraph(path=Path("/nonexistent/kg.json"))
        assert kg.get_stats()["nodes"] == 0


class TestSeed:
    """Poblado automatico del grafo."""

    def test_seed_from_skills(self, kg: KnowledgeGraph) -> None:
        """Seed desde skills debe crear conexiones."""
        count = kg.seed_from_skills(Path(".opencode") / "skills")
        assert count >= 20
        # Cada skill crea 2 nodos (skill + agent), total = count * 2
        assert kg.get_stats()["nodes"] >= 20

    def test_seed_from_adrs(self, kg: KnowledgeGraph, tmp_path: Path) -> None:
        """Seed desde ADRs debe crear conexiones."""
        adr_dir = Path("docs/src/adr")
        if adr_dir.exists():
            count = kg.seed_from_adrs(adr_dir)
            assert count >= 0


class TestSearchByMetadata:
    """Busqueda por metadatos."""

    def test_search_by_metadata(self, kg: KnowledgeGraph) -> None:
        """Buscar nodos por metadata debe funcionar."""
        kg.add_node("skill:test", "skill", metadata={"version": "1.0"})
        results = kg.search_by_metadata("version", "1.0")
        assert "skill:test" in results


class TestStats:
    """Estadisticas del grafo."""

    def test_stats_types(self, kg: KnowledgeGraph) -> None:
        """Stats debe incluir tipos de nodos."""
        kg.add_node("skill:a", "skill")
        kg.add_node("agent:b", "agent")
        stats = kg.get_stats()
        assert stats["types"].get("skill") == 1
        assert stats["types"].get("agent") == 1


class TestSeedFromSkills:
    """seed_from_skills: mapa skill -> agente primario (28 skills, 5 agentes)."""

    def test_crea_una_conexion_por_skill(self, kg: KnowledgeGraph) -> None:
        """Devuelve el numero de skills y crea sus aristas y nodos."""
        assert kg.seed_from_skills(Path(".opencode/skills")) == 28
        stats = kg.get_stats()
        assert stats["edges"] == 28
        # 28 skills + 5 agentes distintos (scientist/builder/guardian/coordinator/evolve)
        assert stats["nodes"] == 33

    @pytest.mark.parametrize(
        ("agente", "esperados"),
        [
            ("scientist", 14),
            ("builder", 7),
            ("guardian", 3),
            ("coordinator", 2),
            ("evolve", 2),
        ],
    )
    def test_rol_asignado_por_skill(
        self, kg: KnowledgeGraph, agente: str, esperados: int
    ) -> None:
        """Cada skill cae en su agente primario (cualquier cambio se nota)."""
        kg.seed_from_skills(Path("."))
        vecinos = kg.query(f"agent:{agente}", relation="uses")
        assert len(vecinos) == esperados

    def test_seed_es_idempotente_en_conteo(self, kg: KnowledgeGraph) -> None:
        """El mapa fijo produce siempre el mismo numero de conexiones."""
        primera = kg.seed_from_skills(Path("."))
        segunda = kg.seed_from_skills(Path("."))
        assert primera == segunda == 28
