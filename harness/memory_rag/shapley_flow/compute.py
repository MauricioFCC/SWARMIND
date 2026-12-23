"""Mixin de calculo Shapley para ``ShapleyFlow``.

Extraido mecanicamente de ``shapley_flow.py`` (regla AGR < 500 lineas).
Contiene la funcion caracteristica ``_characteristic_function`` y los
dos modos de calculo: exacto (O(n * 2^n)) y aproximado por muestreo de
permutaciones (Monte Carlo).
"""
from __future__ import annotations

import itertools
import logging
import math
import time
from typing import Any

from .constants import (
    WEIGHT_KEYWORD_MATCH,
    WEIGHT_LENGTH_PENALTY,
    WEIGHT_POSITION_PREMIUM,
    WEIGHT_SEMANTIC_DENSITY,
    WEIGHT_TOKEN_COUNT,
    _factorial,
)
from .models import _SectionFeatures

logger = logging.getLogger("harness.memory_rag.shapley_flow")


def _token_score(subset: list[_SectionFeatures], features: list[_SectionFeatures]) -> float:
    """Score normalizado de tokens del subconjunto respecto al total.

    Args:
        subset: Caracteristicas del subconjunto.
        features: Caracteristicas de todas las secciones.

    Returns:
        Fraccion de tokens del subconjunto en [0, 1].
    """
    total_tokens = sum(f.token_count for f in subset)
    max_tokens = sum(f.token_count for f in features)
    return total_tokens / max(max_tokens, 1)


def _mean_attr(subset: list[_SectionFeatures], attr: str) -> float:
    """Promedio de un atributo numerico de las secciones del subconjunto.

    Args:
        subset: Caracteristicas del subconjunto.
        attr: Nombre del atributo a promediar.

    Returns:
        Media aritmetica del atributo.
    """
    return sum(float(getattr(f, attr)) for f in subset) / len(subset)


def _position_premium(subset_indices: set[int], size: int) -> float:
    """Prima por posicion con peso exponencial decreciente por indice.

    Args:
        subset_indices: Indices de las secciones del subconjunto.
        size: Numero de secciones del subconjunto.

    Returns:
        Prima media de posicion.
    """
    position_scores = [math.exp(-0.3 * i) for i in subset_indices]
    return sum(position_scores) / max(size, 1)


def _length_penalty(subset: list[_SectionFeatures]) -> float:
    """Penalizacion por secciones cortas (<50 tokens).

    Args:
        subset: Caracteristicas del subconjunto.

    Returns:
        Factor de penalizacion por longitud.
    """
    short_sections = sum(1 for f in subset if f.token_count < 50)
    return 1.0 - (short_sections / len(subset) * 0.5)


def _raise_shapley_timeout(n: int) -> None:
    """Lanza RuntimeError accionable cuando el calculo exacto excede 30s.

    Args:
        n: Numero de secciones del calculo.

    Raises:
        RuntimeError: Siempre, con contexto WHAT/WHY/WHERE/SUGGEST.
    """
    raise RuntimeError(
        f"WHAT: Calculo exacto de Shapley excedio 30s "
        f"para n={n}. "
        f"WHY: El numero de subconjuntos (2^{n}) es demasiado grande. "
        f"WHERE: ShapleyFlow._compute_exact. "
        f"SUGGEST: Aumentar approximate_threshold o usar modo aproximado."
    )


class _ShapleyComputationMixin:
    """Funcion caracteristica y calculo de Shapley Values."""

    _num_permutations: int

    def _characteristic_function(self, subset_indices: set[int], features: list[_SectionFeatures]) -> float:
        """Funcion caracteristica v(S): estima el valor de un subconjunto.

        Combina tokens normalizados, densidad semantica, prima por posicion,
        relevancia por keywords y penalizacion por secciones cortas.

        Args:
            subset_indices: Indices de las secciones en el subconjunto.
            features: Lista completa de caracteristicas.

        Returns:
            Valor escalar del subconjunto [0, 1].
        """
        if not subset_indices:
            return 0.0
        subset_feats = [features[i] for i in subset_indices]
        token_score = _token_score(subset_feats, features)
        avg_density = _mean_attr(subset_feats, "semantic_density")
        position_premium = _position_premium(subset_indices, len(subset_feats))
        avg_keyword = _mean_attr(subset_feats, "keyword_relevance")
        length_penalty = _length_penalty(subset_feats)
        value = (
            WEIGHT_TOKEN_COUNT * token_score
            + WEIGHT_SEMANTIC_DENSITY * avg_density
            + WEIGHT_POSITION_PREMIUM * position_premium
            + WEIGHT_KEYWORD_MATCH * avg_keyword
            + WEIGHT_LENGTH_PENALTY * length_penalty
        )
        return min(max(value, 0.0), 1.0)

    def _compute_exact(
        self,
        features: list[_SectionFeatures],
    ) -> dict[str, float]:
        """Calcula Shapley Values exactos (O(n * 2^n)).

        Args:
            features: Lista de caracteristicas de cada seccion.

        Returns:
            Dict {nombre_seccion: valor_shapley}.

        Raises:
            RuntimeError: Si el calculo excede limites de tiempo.
        """
        n = len(features)
        indices = list(range(n))
        shapley_values: dict[str, float] = {f.name: 0.0 for f in features}
        start_time = time.time()
        section_name_by_idx = {i: features[i].name for i in indices}
        for i in indices:
            marginal_sum = self._exact_marginal_sum(i, n, indices, features)
            shapley_values[section_name_by_idx[i]] = marginal_sum
            if time.time() - start_time > 30.0:
                _raise_shapley_timeout(n)
        elapsed = time.time() - start_time
        logger.debug(
            "ShapleyFlow: calculo exacto completado (n=%d, %.4fs)", n, elapsed,
        )
        return shapley_values

    def _exact_marginal_sum(
        self,
        i: int,
        n: int,
        indices: list[int],
        features: list[_SectionFeatures],
    ) -> float:
        """Suma ponderada de contribuciones marginales del jugador ``i``.

        Args:
            i: Indice del jugador.
            n: Numero total de secciones.
            indices: Todos los indices de secciones.
            features: Caracteristicas de las secciones.

        Returns:
            Valor Shapley exacto del jugador.
        """
        other_indices = [j for j in indices if j != i]
        marginal_sum = 0.0
        for r in range(n):
            for subset in itertools.combinations(other_indices, r):
                s = set(subset)
                v_without = self._characteristic_function(s, features)
                v_with = self._characteristic_function(s | {i}, features)
                weight = _factorial(r) * _factorial(n - r - 1) / _factorial(n)
                marginal_sum += (v_with - v_without) * weight
        return marginal_sum

    def _compute_approximate(
        self,
        features: list[_SectionFeatures],
    ) -> dict[str, float]:
        """Calcula Shapley Values aproximados por muestreo de permutaciones.

        Metodo de permutaciones aleatorias (Monte Carlo):
        Para cada permutacion, calcula la contribucion marginal de cada
        jugador al aparecer en la permutacion.

        Args:
            features: Lista de caracteristicas de cada seccion.

        Returns:
            Dict {nombre_seccion: valor_shapley_aproximado}.
        """
        import random

        n = len(features)
        indices = list(range(n))
        shapley_sum: dict[str, float] = {f.name: 0.0 for f in features}
        section_name_by_idx = {i: features[i].name for i in indices}
        self._run_permutations(features, indices, section_name_by_idx, shapley_sum, random)
        for name in shapley_sum:
            shapley_sum[name] /= self._num_permutations
        logger.debug("ShapleyFlow: calculo aprox completado (n=%d, perm=%d)", n, self._num_permutations)
        return shapley_sum

    def _run_permutations(
        self,
        features: list[_SectionFeatures],
        indices: list[int],
        names: dict[int, str],
        shapley_sum: dict[str, float],
        random_mod: Any,
    ) -> None:
        """Acumula contribuciones marginales por permutacion aleatoria.

        Args:
            features: Caracteristicas de las secciones.
            indices: Indices a permutar in-place.
            names: Nombre de seccion por indice.
            shapley_sum: Acumulador de valores Shapley.
            random_mod: Modulo con ``shuffle`` (``random``).
        """
        for _ in range(self._num_permutations):
            random_mod.shuffle(indices)
            current_set: set[int] = set()
            current_value = 0.0
            for idx in indices:
                new_set = current_set | {idx}
                new_value = self._characteristic_function(new_set, features)
                shapley_sum[names[idx]] += new_value - current_value
                current_set = new_set
                current_value = new_value
