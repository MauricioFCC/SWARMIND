# Research - O(·) como metrica universal y formulas para escribir codigo (ciclo 11.133)

- Fecha: 2026-12-28
- Tarea: verificar si `O(·)` es una metrica de los principios universales y
  buscar formulas matematicas que hagan la escritura de codigo mas eficiente,
  menos costosa, segura y practica, aplicables a los principios universales.
- Fuentes leidas/verificadas con `webfetch` (2026-12-28):
  - [Big O notation](https://en.wikipedia.org/wiki/Big_O_notation): cota
    asintotica superior `f(n)=O(g(n))` y coste en peor caso.
  - [Master theorem](https://en.wikipedia.org/wiki/Master_theorem_(analysis_of_algorithms)):
    resolucion de recurrencias divide-and-conquer `T(n)=aT(n/b)+f(n)`.
  - [Amortized analysis](https://en.wikipedia.org/wiki/Amortized_analysis):
    coste amortizado y metodo del potencial para secuencias de operaciones.
  - [Amdahl's law](https://en.wikipedia.org/wiki/Amdahl%27s_law):
    `S(N)=1/((1-p)+p/N)`, limite `1/(1-p)` al paralelizar.
  - [Little's law](https://en.wikipedia.org/wiki/Little%27s_law): `L = λW`
    (WIP = throughput x cycle time).
  - [Shannon entropy](https://en.wikipedia.org/wiki/Entropy_(information_theory)):
    `H(X) = -Σ p(x) log p(x)` (bits con log2), limite de compresion.
  - [Reliability block diagram](https://en.wikipedia.org/wiki/Reliability_block_diagram):
    serie `R_sys = Π R_i`; paralelo `1 - Π(1-R_i)`.
  - [Cyclomatic complexity](https://en.wikipedia.org/wiki/Cyclomatic_complexity):
    `M = E - N + 2P`.
  - [OWASP Risk Rating Methodology](https://owasp.org/www-community/OWASP_Risk_Rating_Methodology):
    riesgo por probabilidad/impacto (Likelihood x Impact).
  - [Risk assessment](https://en.wikipedia.org/wiki/Risk_assessment): riesgo y
    tolerabilidad coste/beneficio.
  - [Mutation testing](https://en.wikipedia.org/wiki/Mutation_testing):
    fraccion de mutantes muertos como medida de la suite.
  - [Beta distribution](https://en.wikipedia.org/wiki/Beta_distribution):
    media `E[X]=α/(α+β)`, actualizable con Beta-Bernoulli.
- Memoria (MEM): `knowledge_catalog.py search "principios universales metricas O(n) formulas matematicas eficiencia costo seguridad"` consultado; resultados
  `repo:cloudflare/security-audit-skill`, `article:opencode-ai-docs-commands`;
  no habia entrada especifica de formulas (gap registrado con feedback).

## 1. Hipotesis

- **H1 (O(·) ausente como metrica):** el N1 solo menciona `BigO` dentro de
  `CPD`; no define `O(·)` ni una regla de medicion `R(N)=T(2N)/T(N)`. Agregar
  `O(·) medido` al N1 y una seccion N2 con definicion/criterio cierra el gap
  sin cambiar los 52 codigos ni exceder 4500 chars.
- **H2 (formulas aplicables, no decorativas):** un catalogo compacto de
  formulas mapeadas a principios (`CPD/EDV/TST/SEG/TKN/FDE/LBM`) mejora las
  decisiones de diseno, coste, seguridad y pruebas; debe ser consultable y no
  inflar N1 (se ubica en N2/N3 y en un modulo puro).
- **H3 (calculadores ejecutables):** implementar las formulas en
  `harness/quality/principle_metrics.py` con validacion de dominio, tests y
  PBT evita reimplementaciones ambiguas y hacerlas verificables por agentes.

Criterios: exactitud matematica, coste O(1)/O(n) por formula, seguridad de
entradas (ValueError), presupuesto N1, cobertura/gates del stack Python.

## 2. Gap analysis (antes)

- N1: `CPD` dice `BigO ANTES de codear` (no `O(·)` explicito) y `FSZ` mezcla
  complejidad ciclomatica; no hay definicion formal de `O(·)` ni umbral de
  escalado `R(N)` medido.
- N2: contiene formulas aisladas (`E = P(error)·C(error) + C(proceso)`, precio
  efectivo en `TKN`, MS en `TST`), pero sin catalogo comun ni mapeo
  formula->principio.
- N3: checklists por principio sin formulas operativas de coste/cola/
  fiabilidad/riesgo/entropia.
- Codigo: no existe un modulo unico de calculo; cada agente podria inventar
  formulas o unidades.
- Presupuesto: N1 en 4495/4500 chars y 52 codigos; se requiere compactar `CPD`
  sin agregar lineas nuevas ni romper la biyeccion.

## 3. Diseno

- **N1:** `CPD: Competicion | edges+invariants+O(·) medido ANTES de codear | ...`
  (mismo codigo, menos chars; 52 codigos; version 4.3.0 minor).
- **N2 (base_principles.md):** seccion `METRICAS Y FORMULAS UNIVERSALES`
  con definicion `O(·)`, ratio `R(N)=T(2N)/T(N)` (lineal ~2, n log n ~2.2,
  cuadratico ~4), amortizado, coste/ROI/tokens, Amdahl, Little, calidad
  (`coverage`, `MS`, `1-(1-p)^n`), riesgo/fiabilidad (`P×I`, `ALE`, serie/
  paralelo), complejidad ciclomatica `M=E-N+2P`, entropia `H=-Σp log2 p`,
  Beta posterior y matriz formula->principio.
- **N3 (base_principles_full.md):** detalle de uso/ejemplos y anti-patrones
  (no usar formula sin medir; no aplicar O(·) a tareas no algoritmicas).
- **Modulo:** `harness/quality/principle_metrics.py` con funciones puras
  tipadas y validacion; complejidad O(1) por calculo, O(k) en listas de
  fiabilidad/entropia (k componentes), sin dependencias externas.
- **Tests:** `harness/tests/test_principle_metrics.py` (unit + PBT + contrato
  de principios); actualizar version esperada 4.2.0 -> 4.3.0 en tests/docs
  vigentes; spec y docs de cierre.

## 4. Limites honestos

- Las formulas son modelos; sus entradas deben medirse o declararse como
  estimaciones (`[UNVERIFIED]` si no hay medicion).
- `O(·)` es cota asintotica: no sustituye benchmark; se exige `R(N)`/N/2N/4N
  cuando se afirma mejora de rendimiento.
- No se impone una formula unica para coste de negocio: se dan modelos base y
  se pide explicar supuestos/unidades.
