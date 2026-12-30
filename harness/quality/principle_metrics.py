"""Metricas y formulas matematicas aplicables a los principios universales.

WHAT: funciones puras para O(.), coste, fiabilidad, riesgo, calidad y colas.
WHY: hacer medibles CPD/EDV/TST/SEG/TKN/FDE/LBM sin reinterpretaciones ni
dependencias externas; cada funcion valida su dominio y documenta su formula.
WHERE: `.opencode/core/base_principles.md` (N2/N3) y agentes/scripts del harness.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

#: Umbral por defecto para R(N)=T(2N)/T(N): entre lineal (~2) y n log n (~2.2).
LINEAR_RATIO_MAX = 2.5


def _probability(value: float, name: str, where: str) -> float:
    """Valida una probabilidad en [0, 1] y la devuelve.

    Args:
        value: Valor a validar.
        name: Nombre del parametro para el error.
        where: Funcion que realiza la validacion.

    Returns:
        El mismo valor si es valido.

    Raises:
        ValueError: Si el valor no esta en [0, 1].
    """
    if not 0.0 <= value <= 1.0:
        raise ValueError(
            f"WHAT: {name} fuera de [0,1] | WHY: probabilidad invalida | "
            f"WHERE: {where}"
        )
    return value


def _non_negative(value: float, name: str, where: str) -> float:
    """Valida un numero no negativo y lo devuelve.

    Args:
        value: Valor a validar.
        name: Nombre del parametro para el error.
        where: Funcion que realiza la validacion.

    Returns:
        El mismo valor si es valido.

    Raises:
        ValueError: Si el valor es negativo o no finito.
    """
    if not math.isfinite(value) or value < 0.0:
        raise ValueError(
            f"WHAT: {name} negativo/no finito | WHY: entrada invalida | "
            f"WHERE: {where}"
        )
    return value


def scaling_ratio(time_n: float, time_2n: float) -> float:
    """Calcula R(N)=T(2N)/T(N) para medir la complejidad empirica.

    Args:
        time_n: Tiempo medido para tamano N (debe ser > 0).
        time_2n: Tiempo medido para tamano 2N.

    Returns:
        Ratio R(N): ~2 lineal, ~2.2 para n log n, ~4 cuadratico.

    Raises:
        ValueError: Si time_n <= 0 o time_2n < 0.
    """
    if time_n <= 0.0:
        raise ValueError(
            "WHAT: time_n <= 0 | WHY: division invalida | WHERE: scaling_ratio"
        )
    return _non_negative(time_2n, "time_2n", "scaling_ratio") / time_n


def effective_doubling_ratio(
    times: Sequence[float],
    scales: Sequence[float] | None = None,
) -> float:
    """Ratio efectivo por duplicacion a partir de tiempos en escalas.

    Args:
        times: Tiempos medidos en escalas crecientes (al menos 1).
        scales: Escalas correspondientes; default potencias de 2.

    Returns:
        Ratio por duplicacion; ``inf`` si el tiempo base es <= 0.

    Raises:
        ValueError: Longitudes distintas, tiempos negativos o escalas invalidas.
    """
    vals: list[float] = list(times)
    sc: list[float] = list(scales) if scales is not None else [2.0**i for i in range(len(vals))]
    if not vals or len(vals) != len(sc):
        raise ValueError("WHAT: escalas/tiempos invalidos | WHERE: effective_doubling_ratio")
    if any(not math.isfinite(v) or v < 0.0 for v in vals):
        raise ValueError("WHAT: tiempo negativo/no finito | WHERE: effective_doubling_ratio")
    if any(not math.isfinite(s) or s <= 0.0 for s in sc):
        raise ValueError("WHAT: escala invalida | WHERE: effective_doubling_ratio")
    if len(vals) < 2 or sc[-1] <= sc[0]:
        return 1.0
    if vals[0] <= 0.0:
        return math.inf
    doublings = math.log2(sc[-1] / sc[0])
    return float((vals[-1] / vals[0]) ** (1.0 / doublings))


def is_linear_scaling(ratio: float, max_ratio: float = LINEAR_RATIO_MAX) -> bool:
    """Indica si R(N) es compatible con escalado lineal (umbral por defecto 2.5).

    Args:
        ratio: Valor R(N)=T(2N)/T(N) medido.
        max_ratio: Umbral maximo aceptado.

    Returns:
        True si ``0 < ratio <= max_ratio``.

    Raises:
        ValueError: Si ratio <= 0 o max_ratio < 1.
    """
    if ratio <= 0.0 or max_ratio < 1.0:
        raise ValueError(
            "WHAT: parametros de linearidad invalidos | WHY: ratio>0 y "
            "max_ratio>=1 | WHERE: is_linear_scaling"
        )
    return ratio <= max_ratio


def amdahl_speedup(parallel_fraction: float, processors: float) -> float:
    """Calcula S(N)=1/((1-p)+p/N) de la ley de Amdahl.

    Args:
        parallel_fraction: Fraccion paralelizable p en [0, 1].
        processors: Numero de procesadores N > 0.

    Returns:
        Speedup teorico maximo para p y N.

    Raises:
        ValueError: Si p no es probabilidad o processors <= 0.
    """
    p = _probability(parallel_fraction, "parallel_fraction", "amdahl_speedup")
    if processors <= 0.0:
        raise ValueError(
            "WHAT: processors <= 0 | WHY: sin recursos no hay speedup | "
            "WHERE: amdahl_speedup"
        )
    return 1.0 / ((1.0 - p) + (p / processors))


def little_law_wip(arrival_rate: float, cycle_time: float) -> float:
    """Calcula L=lambda*W de la ley de Little (WIP promedio).

    Args:
        arrival_rate: Tasa de llegada/throughput lambda >= 0.
        cycle_time: Tiempo medio en el sistema W >= 0.

    Returns:
        Numero promedio de elementos en el sistema L.

    Raises:
        ValueError: Si lambda o W son negativos.
    """
    rate = _non_negative(arrival_rate, "arrival_rate", "little_law_wip")
    time = _non_negative(cycle_time, "cycle_time", "little_law_wip")
    return rate * time


def _validate_reliabilities(
    reliabilities: Sequence[float], where: str
) -> list[float]:
    """Valida una secuencia de fiabilidades en [0, 1]."""
    return [_probability(value, "reliability", where) for value in reliabilities]


def series_reliability(reliabilities: Sequence[float]) -> float:
    """Calcula R_sys=prod(R_i) para componentes en serie.

    Args:
        reliabilities: Fiabilidades R_i en [0, 1] de cada componente.

    Returns:
        Fiabilidad del sistema en serie (1.0 si la secuencia esta vacia).

    Raises:
        ValueError: Si alguna fiabilidad esta fuera de [0, 1].
    """
    values = _validate_reliabilities(reliabilities, "series_reliability")
    return math.prod(values)


def parallel_reliability(reliabilities: Sequence[float]) -> float:
    """Calcula R_sys=1-prod(1-R_i) para componentes redundantes en paralelo.

    Args:
        reliabilities: Fiabilidades R_i en [0, 1] de cada componente.

    Returns:
        Fiabilidad del sistema en paralelo (0.0 si la secuencia esta vacia).

    Raises:
        ValueError: Si alguna fiabilidad esta fuera de [0, 1].
    """
    values = _validate_reliabilities(reliabilities, "parallel_reliability")
    return 1.0 - math.prod(1.0 - value for value in values)


def risk_score(likelihood: float, impact: float) -> float:
    """Calcula Riesgo = Probabilidad * Impacto (OWASP, ambos normalizados).

    Args:
        likelihood: Probabilidad del evento en [0, 1].
        impact: Impacto normalizado en [0, 1].

    Returns:
        Score de riesgo en [0, 1].

    Raises:
        ValueError: Si probabilidad o impacto estan fuera de rango.
    """
    prob = _probability(likelihood, "likelihood", "risk_score")
    damage = _probability(impact, "impact", "risk_score")
    return prob * damage


def annualized_loss_expectancy(aro: float, sle: float) -> float:
    """Calcula ALE = ARO * SLE (perdida anual esperada).

    Args:
        aro: Tasa anual de ocurrencia >= 0.
        sle: Perdida por evento >= 0.

    Returns:
        Perdida anual esperada en las mismas unidades que SLE.

    Raises:
        ValueError: Si ARO o SLE son negativos.
    """
    rate = _non_negative(aro, "aro", "annualized_loss_expectancy")
    loss = _non_negative(sle, "sle", "annualized_loss_expectancy")
    return rate * loss


def mutation_score(killed: int, total: int, equivalent: int = 0) -> float:
    """Calcula MS = killed / (total - equivalent).

    Args:
        killed: Mutantes muertos por la suite.
        total: Mutantes totales generados.
        equivalent: Mutantes equivalentes (se excluyen del denominador).

    Returns:
        Score de mutacion en [0, 1].

    Raises:
        ValueError: Si las cuentas son invalidas o no hay mutantes utiles.
    """
    if killed < 0 or total <= 0 or equivalent < 0 or equivalent > total:
        raise ValueError(
            "WHAT: cuentas de mutacion invalidas | WHY: total>0, 0<=killed, "
            "0<=equivalent<=total | WHERE: mutation_score"
        )
    denominator = total - equivalent
    if denominator <= 0 or killed > denominator:
        raise ValueError(
            "WHAT: mutantes utiles inconsistentes | WHY: killed<=total-equivalent "
            "y denominador>0 | WHERE: mutation_score"
        )
    return killed / denominator


def detection_probability(p: float, trials: int) -> float:
    """Calcula 1-(1-p)^n, probabilidad de detectar al menos un fallo en n intentos.

    Args:
        p: Probabilidad de detectar el fallo en un intento, en [0, 1].
        trials: Numero de intentos independientes n >= 0.

    Returns:
        Probabilidad de deteccion en [0, 1] (0.0 si trials=0).

    Raises:
        ValueError: Si p esta fuera de [0, 1] o trials < 0.
    """
    prob = _probability(p, "p", "detection_probability")
    if trials < 0:
        raise ValueError(
            "WHAT: trials < 0 | WHY: no hay intentos negativos | "
            "WHERE: detection_probability"
        )
    return 1.0 - (1.0 - prob) ** trials


def shannon_entropy(probabilities: Sequence[float]) -> float:
    """Calcula H(X) = -sum p_i log2(p_i) en bits.

    Args:
        probabilities: Distribucion discreta (no vacia, suma ~1, p_i en [0,1]).

    Returns:
        Entropia de Shannon en bits, en [0, log2(n)].

    Raises:
        ValueError: Si la secuencia esta vacia, fuera de rango o no suma 1.
    """
    if not probabilities:
        raise ValueError(
            "WHAT: distribucion vacia | WHY: entropia indefinida | "
            "WHERE: shannon_entropy"
        )
    values = [_probability(p, "probability", "shannon_entropy") for p in probabilities]
    if abs(math.fsum(values) - 1.0) > 1e-9:
        raise ValueError(
            "WHAT: probabilidades no suman 1 | WHY: distribucion invalida | "
            "WHERE: shannon_entropy"
        )
    return -math.fsum(p * math.log2(p) for p in values if p > 0.0)


def cyclomatic_complexity(edges: int, nodes: int, components: int = 1) -> int:
    """Calcula McCabe M = E - N + 2P sobre el grafo de control.

    Args:
        edges: Numero de aristas E >= 0.
        nodes: Numero de nodos N >= 1.
        components: Componentes conectados P >= 1.

    Returns:
        Complejidad ciclomatica M >= 1.

    Raises:
        ValueError: Si el grafo es invalido o M < 1.
    """
    if edges < 0 or nodes < 1 or components < 1:
        raise ValueError(
            "WHAT: grafo invalido | WHY: E>=0, N>=1, P>=1 | "
            "WHERE: cyclomatic_complexity"
        )
    value = edges - nodes + 2 * components
    if value < 1:
        raise ValueError(
            "WHAT: complejidad < 1 | WHY: control-flow invalido | "
            "WHERE: cyclomatic_complexity"
        )
    return value


def effective_token_cost(
    input_tokens: int,
    cache_miss_ratio: float,
    input_price: float,
    output_tokens: int,
    output_price: float,
) -> float:
    """Calcula EIP = in*miss_ratio*price_in + out*price_out (TKN).

    Args:
        input_tokens: Tokens de entrada.
        cache_miss_ratio: Fraccion de entrada no cacheada en [0, 1].
        input_price: Precio por token de entrada >= 0.
        output_tokens: Tokens de salida.
        output_price: Precio por token de salida >= 0.

    Returns:
        Coste efectivo en las unidades de precio.

    Raises:
        ValueError: Si tokens/precios son negativos o miss_ratio no es probabilidad.
    """
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("WHAT: tokens negativos | WHY: invalido | WHERE: effective_token_cost")
    miss = _probability(cache_miss_ratio, "cache_miss_ratio", "effective_token_cost")
    price_in = _non_negative(input_price, "input_price", "effective_token_cost")
    price_out = _non_negative(output_price, "output_price", "effective_token_cost")
    return input_tokens * miss * price_in + output_tokens * price_out


def return_on_investment(benefit: float, cost: float) -> float:
    """Calcula ROI = (beneficio - coste) / coste.

    Args:
        benefit: Beneficio esperado >= 0.
        cost: Coste de la accion > 0.

    Returns:
        ROI como fraccion (0.5 = 50 %).

    Raises:
        ValueError: Si benefit < 0 o cost <= 0.
    """
    gain = _non_negative(benefit, "benefit", "return_on_investment")
    if cost <= 0.0:
        raise ValueError(
            "WHAT: cost <= 0 | WHY: division invalida | WHERE: return_on_investment"
        )
    return (gain - cost) / cost


def pareto_improves(
    quality_before: float,
    quality_after: float,
    cost_before: float,
    cost_after: float,
) -> bool:
    """Evalua el criterio Pareto Δquality > 0 y Δcost < 0.

    Args:
        quality_before: Calidad/valor antes del cambio.
        quality_after: Calidad/valor despues del cambio.
        cost_before: Coste antes del cambio >= 0.
        cost_after: Coste despues del cambio >= 0.

    Returns:
        True si mejora calidad y reduce coste de forma estricta.

    Raises:
        ValueError: Si algun coste es negativo o no finito.
    """
    before = _non_negative(cost_before, "cost_before", "pareto_improves")
    after = _non_negative(cost_after, "cost_after", "pareto_improves")
    return quality_after > quality_before and after < before


def beta_posterior_mean(
    successes: int,
    failures: int,
    alpha: float = 1.0,
    beta: float = 1.0,
) -> float:
    """Calcula E[X]=(alpha+successes)/(alpha+beta+successes+failures).

    Args:
        successes: Exitos observados >= 0.
        failures: Fallos observados >= 0.
        alpha: Prior Beta alpha > 0 (default 1.0).
        beta: Prior Beta beta > 0 (default 1.0).

    Returns:
        Media posterior en (0, 1).

    Raises:
        ValueError: Si conteos son negativos o alpha/beta <= 0.
    """
    if successes < 0 or failures < 0 or alpha <= 0.0 or beta <= 0.0:
        raise ValueError(
            "WHAT: parametros Beta invalidos | WHY: conteos>=0, alpha/beta>0 | "
            "WHERE: beta_posterior_mean"
        )
    return (alpha + successes) / (alpha + beta + successes + failures)


__all__ = [
    "LINEAR_RATIO_MAX",
    "amdahl_speedup",
    "annualized_loss_expectancy",
    "beta_posterior_mean",
    "cyclomatic_complexity",
    "detection_probability",
    "effective_doubling_ratio",
    "effective_token_cost",
    "is_linear_scaling",
    "little_law_wip",
    "mutation_score",
    "parallel_reliability",
    "pareto_improves",
    "return_on_investment",
    "risk_score",
    "scaling_ratio",
    "series_reliability",
    "shannon_entropy",
]
