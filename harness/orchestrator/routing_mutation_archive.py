"""routing_mutation_archive.py — Archivo Quality-Diversity (MAP-Elites/CVT).

WHAT: Contenedor que conserva la mejor variante por nicho, calcula novedad
semantica media frente al archivo y expone descriptores ocupados estables.
WHY: Evita el Diversity Collapse manteniendo varias elites por descriptor
(Mouret & Clune 2015; Lehman & Stanley 2011).
WHERE: Usado por ``evaluate_and_archive`` y re-exportado por la fachada
``routing_mutation``.
"""

from __future__ import annotations

from harness.orchestrator.routing_mutation_descriptor import genome_distance
from harness.orchestrator.routing_mutation_schema import (
    RoutingGenome,
    ScoredGenome,
    logger,
)


class QDArchive:
    """Archivo Quality-Diversity: mejor variante por nicho (MAP-Elites/CVT).

    Nunca colapsa a una unica elite: cada nicho conserva su mejor genoma.
    """

    def __init__(self) -> None:
        """Inicializa un archivo vacio."""
        self._niches: dict[str, ScoredGenome] = {}

    def add(self, scored: ScoredGenome) -> bool:
        """Incorpora una variante si mejora la mejor de su nicho.

        Args:
            scored: Variante puntuada con su descriptor.

        Returns:
            True si se archivo (nicho nuevo o mejora); False si se descarto.
        """
        existing = self._niches.get(scored.descriptor)
        if existing is not None and scored.fitness <= existing.fitness:
            logger.debug(
                "QDArchive: descartada en nicho %s (%.3f <= %.3f)",
                scored.descriptor, scored.fitness, existing.fitness,
            )
            return False
        self._niches[scored.descriptor] = scored
        logger.debug("QDArchive: archivada en nicho %s", scored.descriptor)
        return True

    def best_per_niche(self) -> dict[str, ScoredGenome]:
        """Copia del mejor genoma por nicho.

        Returns:
            Mapa descriptor -> ScoredGenome (copia defensiva).
        """
        return dict(self._niches)

    @property
    def size(self) -> int:
        """Numero de nichos ocupados del archivo."""
        return len(self._niches)

    def niches(self) -> tuple[str, ...]:
        """Descriptores de nicho ocupados, ordenados (determinista).

        Returns:
            Tupla ordenada de claves de nicho.
        """
        return tuple(sorted(self._niches))

    def novelty(self, genome: RoutingGenome) -> float:
        """Distancia semantica media del genoma al resto del archivo.

        Args:
            genome: Genoma consultado.

        Returns:
            Media de distancias en [0, 1]; 0.0 si el archivo esta vacio.
        """
        if not self._niches:
            return 0.0
        distances = [
            genome_distance(genome, scored.genome)
            for scored in self._niches.values()
        ]
        return sum(distances) / len(distances)
