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

### `apply(op: Operator, \*children: Expr, window: int \| None = None) -> Expr`

Aplica un operador a sus hijos (valida aritad y ventana).

### `complexity(expr: Expr) -> int`

Cuenta los nodos del AST (AlphaAgent: parameter/complexity control).

### `validate\_expr(expr: Expr, max\_nodes: int \| None = None) -> None`

Valida un AST completo (sandbox: nada invalido entra al evaluador).

### `to\_formula(expr: Expr) -> str`

Serializa el AST a formula canonica determinista.

### `to\_dict(expr: Expr) -> dict[str, Any]`

Serializa el AST a JSON-valido (formato de salida del LLM).

### `parse\_expr(data: Mapping[str, Any]) -> Expr`

Reconstruye y valida un AST desde JSON del LLM (sandbox de entrada).

### `abstract\_gene(expr: Expr) -> str`

Gene abstracto del AST: formula con las ventanas colapsadas a "t".

### `subtree\_similarity(a: Expr, b: Expr) -> float`

Jaccard sobre multiconjuntos de genes abstractos de todos los subtrees.

### `forbidden\_genes(corpus: Sequence[Expr], top\_k: int) -> frozenset[str]`

Conjunto prohibido: los genes abstractos mas frecuentes del corpus.

### `violates\_fsa(expr: Expr, forbidden: frozenset[str]) -> bool`

Detecta si el AST contiene un motif abstracto prohibido (FSA).
