<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.alpha_zoo`

Alpha Zoo persistente (spec frontera 11.16 — AlphaMCTS + AlphaAgent + Hubble).

## `FactorFamily(str, Enum)`

Familias de factores (Hubble: exploracion y seleccion por familia).

## `ZooEntry`

Factor validado almacenado en el zoo.

### `classify\_family(expr: Expr) -> FactorFamily`

Clasifica un AST en familia (heuristica determinista, orden fijo).

**Parámetros:**

- `expr`: AST del factor.

**Retorna:** Familia del factor.

## `AlphaZoo`

Zoo durable de factores + KB de fallos + seleccion family-aware.

### `is\_similar(expr: Expr, \*, min\_originality: float = DEFAULT\_MIN\_ORIGINALITY) -> bool`

True si el AST choca con una entrada existente (anti-crowding).

**Parámetros:**

- `expr`: Candidato a depositar.
- `min\_originality`: Similitud maxima tolerada vs factores existentes.

**Retorna:** True si es duplicado por formula o similitud >= min\_originality.

### `add(entry: ZooEntry, \*, min\_originality: float = DEFAULT\_MIN\_ORIGINALITY) -> bool`

Agrega un factor si pasa dedup + gate de originalidad.

**Parámetros:**

- `entry`: Factor validado a incorporar.
- `min\_originality`: Similitud maxima tolerada vs factores existentes.

**Retorna:** True si entro al zoo; False si es duplicado o demasiado similar

**Retorna:** (motif crowded — el caller debe registrar el rechazo).

### `top\_k(k: int, \*, per\_family\_cap: int \| None = None) -> tuple[ZooEntry, ...]`

Top-k por score con diversidad opcional por familia (Hubble).

**Parámetros:**

- `k`: Tamano maximo del top set.
- `per\_family\_cap`: Si se indica, cuota maxima por familia.

**Retorna:** Entradas ordenadas por (-score, formula); con cap, se llena

**Retorna:** greedy respetando la cuota familiar.

### `record\_failure(formula: str, mode: str) -> None`

Registra un factor fallido en la KB categorizada (AlphaAgent).

**Parámetros:**

- `formula`: Formula canonica rechazada.
- `mode`: Modo de fallo (p. ej. "metricas", "fsa", "complejidad").

### `failure\_modes() -> Mapping[str, int]`

Conteo de fallos por modo (feedback para prompts de iteracion).
