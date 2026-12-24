<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.alpha_mining.factor_dsl_types`

Tipos, AST y gates estructurales del DSL de factores de alpha.

## `Field(str, Enum)`

Columnas de entrada del panel (hojas del AST).

## `Operator(str, Enum)`

Operadores del DSL (registro cerrado: sin code libre del LLM).

## `Expr`

AST inmutable de un factor: hoja (field) o aplicacion (op + hijos).

### `leaf(field: Field) -> Expr`

Crea una hoja que referencia una columna del panel.

**Parámetros:**

- `field`: Columna (p. ej. ``Field.CLOSE``).

**Retorna:** Hoja validada.

### `apply(op: Operator, \*children: Expr, window: int \| None = None) -> Expr`

Aplica un operador a sus hijos (valida aritad y ventana).

**Parámetros:**

- `op`: Operador del registro.
- `children`: Sub-arboles hijos (aridad fija por operador).
- `window`: Ventana temporal (obligatoria solo en operadores windowed).

**Retorna:** Nodo interno validado.

**Lanza:**

- `ValueError`: Si aritad, ventana o sub-arboles son invalidos.

### `complexity(expr: Expr) -> int`

Cuenta los nodos del AST (AlphaAgent: parameter/complexity control).

**Parámetros:**

- `expr`: Arbol a medir.

**Retorna:** Numero total de nodos (hojas + internos).

### `validate\_expr(expr: Expr, max\_nodes: int \| None = None) -> None`

Valida un AST completo (sandbox: nada invalido entra al evaluador).

**Parámetros:**

- `expr`: Arbol a validar.
- `max\_nodes`: Si se indica, limite superior de complejidad.

**Lanza:**

- `ValueError`: Si la forma, aritad, ventana o complejidad son invalidas.

### `to\_formula(expr: Expr) -> str`

Serializa el AST a formula canonica determinista.

**Parámetros:**

- `expr`: Arbol a serializar.

**Retorna:** Texto tipo ``ts\_mean(close, 20)``.

### `to\_dict(expr: Expr) -> dict[str, Any]`

Serializa el AST a JSON-valido (formato de salida del LLM).

**Parámetros:**

- `expr`: Arbol a serializar.

**Retorna:** Mapping ``{"field": ...}`` o ``{"op", "window"?, "children"}``.

### `parse\_expr(data: Mapping[str, Any]) -> Expr`

Reconstruye y valida un AST desde JSON del LLM (sandbox de entrada).

**Parámetros:**

- `data`: JSON mapeado por el generador.

**Retorna:** AST validado equivalente (``parse\_expr(to\_dict(e)) == e``).

**Lanza:**

- `ValueError`: Si el JSON no es un mapping o usa operadores/campos
desconocidos o formas invalidas.

### `abstract\_gene(expr: Expr) -> str`

Gene abstracto del AST: formula con las ventanas colapsadas a "t".

**Parámetros:**

- `expr`: AST a abstraer.

**Retorna:** Formula canonica abstracta.

### `subtree\_similarity(a: Expr, b: Expr) -> float`

Jaccard sobre multiconjuntos de genes abstractos de todos los subtrees.

**Parámetros:**

- `a`: Primer AST.
- `b`: Segundo AST.

**Retorna:** Similitud en [0, 1] (1.0 = misma estructura de motivos).

### `forbidden\_genes(corpus: Sequence[Expr], top\_k: int) -> frozenset[str]`

Conjunto prohibido: los genes abstractos mas frecuentes del corpus.

**Parámetros:**

- `corpus`: Formulaes de factores existentes (zoo).
- `top\_k`: Numero de genes a prohibir.

**Retorna:** frozenset con los ``top\_k`` genes mas frecuentes (empates: orden

**Retorna:** de aparicion, Counter es estable).

### `violates\_fsa(expr: Expr, forbidden: frozenset[str]) -> bool`

Detecta si el AST contiene un motif abstracto prohibido (FSA).

**Parámetros:**

- `expr`: Candidato a evaluar.
- `forbidden`: Genes abstractos prohibidos.

**Retorna:** True si algun subtree tiene su gene en el conjunto prohibido.
