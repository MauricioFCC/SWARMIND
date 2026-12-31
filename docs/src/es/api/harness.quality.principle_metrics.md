<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.principle_metrics`

Metricas y formulas matematicas aplicables a los principios universales.

### `scaling\_ratio(time\_n: float, time\_2n: float) -> float`

Calcula R(N)=T(2N)/T(N) para medir la complejidad empirica.

**Parámetros:**

- `time\_n`: Tiempo medido para tamano N (debe ser > 0).
- `time\_2n`: Tiempo medido para tamano 2N.

**Retorna:** Ratio R(N): ~2 lineal, ~2.2 para n log n, ~4 cuadratico.

**Lanza:**

- `ValueError`: Si time\_n <= 0 o time\_2n < 0.

### `effective\_doubling\_ratio(times: Sequence[float], scales: Sequence[float] \| None = None) -> float`

Ratio efectivo por duplicacion a partir de tiempos en escalas.

**Parámetros:**

- `times`: Tiempos medidos en escalas crecientes (al menos 1).
- `scales`: Escalas correspondientes; default potencias de 2.

**Retorna:** Ratio por duplicacion; ``inf`` si el tiempo base es <= 0.

**Lanza:**

- `ValueError`: Longitudes distintas, tiempos negativos o escalas invalidas.

### `is\_linear\_scaling(ratio: float, max\_ratio: float = LINEAR\_RATIO\_MAX) -> bool`

Indica si R(N) es compatible con escalado lineal (umbral por defecto 2.5).

**Parámetros:**

- `ratio`: Valor R(N)=T(2N)/T(N) medido.
- `max\_ratio`: Umbral maximo aceptado.

**Retorna:** True si ``0 < ratio <= max\_ratio``.

**Lanza:**

- `ValueError`: Si ratio <= 0 o max\_ratio < 1.

### `amdahl\_speedup(parallel\_fraction: float, processors: float) -> float`

Calcula S(N)=1/((1-p)+p/N) de la ley de Amdahl.

**Parámetros:**

- `parallel\_fraction`: Fraccion paralelizable p en [0, 1].
- `processors`: Numero de procesadores N > 0.

**Retorna:** Speedup teorico maximo para p y N.

**Lanza:**

- `ValueError`: Si p no es probabilidad o processors <= 0.

### `little\_law\_wip(arrival\_rate: float, cycle\_time: float) -> float`

Calcula L=lambda\*W de la ley de Little (WIP promedio).

**Parámetros:**

- `arrival\_rate`: Tasa de llegada/throughput lambda >= 0.
- `cycle\_time`: Tiempo medio en el sistema W >= 0.

**Retorna:** Numero promedio de elementos en el sistema L.

**Lanza:**

- `ValueError`: Si lambda o W son negativos.

### `series\_reliability(reliabilities: Sequence[float]) -> float`

Calcula R\_sys=prod(R\_i) para componentes en serie.

**Parámetros:**

- `reliabilities`: Fiabilidades R\_i en [0, 1] de cada componente.

**Retorna:** Fiabilidad del sistema en serie (1.0 si la secuencia esta vacia).

**Lanza:**

- `ValueError`: Si alguna fiabilidad esta fuera de [0, 1].

### `parallel\_reliability(reliabilities: Sequence[float]) -> float`

Calcula R\_sys=1-prod(1-R\_i) para componentes redundantes en paralelo.

**Parámetros:**

- `reliabilities`: Fiabilidades R\_i en [0, 1] de cada componente.

**Retorna:** Fiabilidad del sistema en paralelo (0.0 si la secuencia esta vacia).

**Lanza:**

- `ValueError`: Si alguna fiabilidad esta fuera de [0, 1].

### `risk\_score(likelihood: float, impact: float) -> float`

Calcula Riesgo = Probabilidad \* Impacto (OWASP, ambos normalizados).

**Parámetros:**

- `likelihood`: Probabilidad del evento en [0, 1].
- `impact`: Impacto normalizado en [0, 1].

**Retorna:** Score de riesgo en [0, 1].

**Lanza:**

- `ValueError`: Si probabilidad o impacto estan fuera de rango.

### `annualized\_loss\_expectancy(aro: float, sle: float) -> float`

Calcula ALE = ARO \* SLE (perdida anual esperada).

**Parámetros:**

- `aro`: Tasa anual de ocurrencia >= 0.
- `sle`: Perdida por evento >= 0.

**Retorna:** Perdida anual esperada en las mismas unidades que SLE.

**Lanza:**

- `ValueError`: Si ARO o SLE son negativos.

### `mutation\_score(killed: int, total: int, equivalent: int = 0) -> float`

Calcula MS = killed / (total - equivalent).

**Parámetros:**

- `killed`: Mutantes muertos por la suite.
- `total`: Mutantes totales generados.
- `equivalent`: Mutantes equivalentes (se excluyen del denominador).

**Retorna:** Score de mutacion en [0, 1].

**Lanza:**

- `ValueError`: Si las cuentas son invalidas o no hay mutantes utiles.

### `detection\_probability(p: float, trials: int) -> float`

Calcula 1-(1-p)^n, probabilidad de detectar al menos un fallo en n intentos.

**Parámetros:**

- `p`: Probabilidad de detectar el fallo en un intento, en [0, 1].
- `trials`: Numero de intentos independientes n >= 0.

**Retorna:** Probabilidad de deteccion en [0, 1] (0.0 si trials=0).

**Lanza:**

- `ValueError`: Si p esta fuera de [0, 1] o trials < 0.

### `shannon\_entropy(probabilities: Sequence[float]) -> float`

Calcula H(X) = -sum p\_i log2(p\_i) en bits.

**Parámetros:**

- `probabilities`: Distribucion discreta (no vacia, suma ~1, p\_i en [0,1]).

**Retorna:** Entropia de Shannon en bits, en [0, log2(n)].

**Lanza:**

- `ValueError`: Si la secuencia esta vacia, fuera de rango o no suma 1.

### `cyclomatic\_complexity(edges: int, nodes: int, components: int = 1) -> int`

Calcula McCabe M = E - N + 2P sobre el grafo de control.

**Parámetros:**

- `edges`: Numero de aristas E >= 0.
- `nodes`: Numero de nodos N >= 1.
- `components`: Componentes conectados P >= 1.

**Retorna:** Complejidad ciclomatica M >= 1.

**Lanza:**

- `ValueError`: Si el grafo es invalido o M < 1.

### `effective\_token\_cost(input\_tokens: int, cache\_miss\_ratio: float, input\_price: float, output\_tokens: int, output\_price: float) -> float`

Calcula EIP = in\*miss\_ratio\*price\_in + out\*price\_out (TKN).

**Parámetros:**

- `input\_tokens`: Tokens de entrada.
- `cache\_miss\_ratio`: Fraccion de entrada no cacheada en [0, 1].
- `input\_price`: Precio por token de entrada >= 0.
- `output\_tokens`: Tokens de salida.
- `output\_price`: Precio por token de salida >= 0.

**Retorna:** Coste efectivo en las unidades de precio.

**Lanza:**

- `ValueError`: Si tokens/precios son negativos o miss\_ratio no es probabilidad.

### `return\_on\_investment(benefit: float, cost: float) -> float`

Calcula ROI = (beneficio - coste) / coste.

**Parámetros:**

- `benefit`: Beneficio esperado >= 0.
- `cost`: Coste de la accion > 0.

**Retorna:** ROI como fraccion (0.5 = 50 %).

**Lanza:**

- `ValueError`: Si benefit < 0 o cost <= 0.

### `pareto\_improves(quality\_before: float, quality\_after: float, cost\_before: float, cost\_after: float) -> bool`

Evalua el criterio Pareto Δquality > 0 y Δcost < 0.

**Parámetros:**

- `quality\_before`: Calidad/valor antes del cambio.
- `quality\_after`: Calidad/valor despues del cambio.
- `cost\_before`: Coste antes del cambio >= 0.
- `cost\_after`: Coste despues del cambio >= 0.

**Retorna:** True si mejora calidad y reduce coste de forma estricta.

**Lanza:**

- `ValueError`: Si algun coste es negativo o no finito.

### `beta\_posterior\_mean(successes: int, failures: int, alpha: float = 1.0, beta: float = 1.0) -> float`

Calcula E[X]=(alpha+successes)/(alpha+beta+successes+failures).

**Parámetros:**

- `successes`: Exitos observados >= 0.
- `failures`: Fallos observados >= 0.
- `alpha`: Prior Beta alpha > 0 (default 1.0).
- `beta`: Prior Beta beta > 0 (default 1.0).

**Retorna:** Media posterior en (0, 1).

**Lanza:**

- `ValueError`: Si conteos son negativos o alpha/beta <= 0.
