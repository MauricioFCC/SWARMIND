"""Tipos, AST y gates estructurales del DSL de factores de alpha.

Submodulo de ``factor_dsl.py`` (SP-18): enums ``Field``/``Operator``,
constantes, AST ``Expr``, validacion/serializacion y utilidades de
similitud/FSA. La fachada re-exporta toda la API publica e historica.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any

#: Maximo de nodos de un AST (AlphaAgent: complexity control).
MAX_NODES = 32
#: Ventana temporal minima aceptada.
MIN_WINDOW = 2
#: Ventana temporal maxima aceptada.
MAX_WINDOW = 250
#: Epsilon numerica para division y desviacion.
EPS = 1e-12


class Field(str, Enum):
    """Columnas de entrada del panel (hojas del AST)."""

    OPEN = "open"
    HIGH = "high"
    LOW = "low"
    CLOSE = "close"
    VOLUME = "volume"
    RETURNS = "returns"


class Operator(str, Enum):
    """Operadores del DSL (registro cerrado: sin code libre del LLM)."""

    RANK = "rank"
    TS_RANK = "ts_rank"
    TS_MEAN = "ts_mean"
    TS_STD = "ts_std"
    TS_MAX = "ts_max"
    TS_MIN = "ts_min"
    DELTA = "delta"
    ZSCORE = "zscore"
    SCALE = "scale"
    SIGN = "sign"
    ABS = "abs"
    LOG = "log"
    ADD = "add"
    SUB = "sub"
    MUL = "mul"
    DIV = "div"
    TS_CORR = "ts_corr"


#: Aritad (numero de hijos) exigida por operador.
_ARITY: dict[Operator, int] = {
    Operator.RANK: 1,
    Operator.TS_RANK: 1,
    Operator.TS_MEAN: 1,
    Operator.TS_STD: 1,
    Operator.TS_MAX: 1,
    Operator.TS_MIN: 1,
    Operator.DELTA: 1,
    Operator.ZSCORE: 1,
    Operator.SCALE: 1,
    Operator.SIGN: 1,
    Operator.ABS: 1,
    Operator.LOG: 1,
    Operator.ADD: 2,
    Operator.SUB: 2,
    Operator.MUL: 2,
    Operator.DIV: 2,
    Operator.TS_CORR: 2,
}

#: Operadores que consumen ventana temporal.
_WINDOWED = frozenset(
    {
        Operator.TS_RANK,
        Operator.TS_MEAN,
        Operator.TS_STD,
        Operator.TS_MAX,
        Operator.TS_MIN,
        Operator.DELTA,
        Operator.ZSCORE,
        Operator.TS_CORR,
    }
)


@dataclass(frozen=True)
class Expr:
    """AST inmutable de un factor: hoja (field) o aplicacion (op + hijos).

    Attributes:
        op: Operador interno; None en hojas.
        field: Campo hoja; None en nodos internos.
        window: Ventana temporal (solo operadores windowed).
        children: Sub-arboles hijos.
    """

    op: Operator | None
    field: Field | None
    window: int | None
    children: tuple[Expr, ...]

    @classmethod
    def leaf(cls, field: Field) -> Expr:
        """Crea una hoja que referencia una columna del panel.

        Args:
            field: Columna (p. ej. ``Field.CLOSE``).

        Returns:
            Hoja validada.
        """
        return cls(op=None, field=field, window=None, children=())

    @classmethod
    def apply(cls, op: Operator, *children: Expr, window: int | None = None) -> Expr:
        """Aplica un operador a sus hijos (valida aritad y ventana).

        Args:
            op: Operador del registro.
            children: Sub-arboles hijos (aridad fija por operador).
            window: Ventana temporal (obligatoria solo en operadores windowed).

        Returns:
            Nodo interno validado.

        Raises:
            ValueError: Si aritad, ventana o sub-arboles son invalidos.
        """
        expr = cls(op=op, field=None, window=window, children=tuple(children))
        validate_expr(expr)
        return expr


def complexity(expr: Expr) -> int:
    """Cuenta los nodos del AST (AlphaAgent: parameter/complexity control).

    Args:
        expr: Arbol a medir.

    Returns:
        Numero total de nodos (hojas + internos).
    """
    return 1 + sum(complexity(child) for child in expr.children)


def validate_expr(expr: Expr, max_nodes: int | None = None) -> None:
    """Valida un AST completo (sandbox: nada invalido entra al evaluador).

    Args:
        expr: Arbol a validar.
        max_nodes: Si se indica, limite superior de complejidad.

    Raises:
        ValueError: Si la forma, aritad, ventana o complejidad son invalidas.
    """
    if expr.op is None:
        _validate_leaf(expr)
        return
    _validate_node(expr)
    for child in expr.children:
        validate_expr(child, max_nodes)
    if max_nodes is not None and complexity(expr) > max_nodes:
        raise ValueError(
            f"WHAT: AST con {complexity(expr)} nodos > maximo {max_nodes}. "
            "WHY: complexity control (anti-overfitting). WHERE: validate_expr."
        )


def _validate_leaf(expr: Expr) -> None:
    """Valida una hoja del AST (field sin hijos ni ventana).

    Args:
        expr: Nodo hoja a validar.

    Raises:
        ValueError: Si la hoja no tiene field o trae hijos/ventana.
    """
    if expr.field is None or expr.children or expr.window is not None:
        raise ValueError(
            "WHAT: hoja invalida (se exige field sin hijos ni ventana). "
            "WHY: el AST debe ser una hoja limpia. WHERE: validate_expr."
        )


def _validate_node(expr: Expr) -> None:
    """Valida aridad y ventana de un nodo interno del AST.

    Args:
        expr: Nodo interno (``op`` no es None).

    Raises:
        ValueError: Si la aridad o la ventana no cumplen el registro DSL.
    """
    op = expr.op
    if op is None:
        return
    expected = _ARITY[op]
    if len(expr.children) != expected:
        raise ValueError(
            f"WHAT: operador '{op.value}' con {len(expr.children)} hijos, "
            f"se esperan {expected}. WHY: aritad del registro DSL. "
            "WHERE: validate_expr."
        )
    if op in _WINDOWED and not MIN_WINDOW <= (expr.window or 0) <= MAX_WINDOW:
        raise ValueError(
            f"WHAT: ventana {expr.window} fuera de [{MIN_WINDOW}, {MAX_WINDOW}] "
            f"para '{op.value}'. WHY: rolling invalido. WHERE: validate_expr."
        )
    if op not in _WINDOWED and expr.window is not None:
        raise ValueError(
            f"WHAT: '{op.value}' no admite ventana. WHY: es elemento a "
            "elemento. WHERE: validate_expr."
        )


def to_formula(expr: Expr) -> str:
    """Serializa el AST a formula canonica determinista.

    Args:
        expr: Arbol a serializar.

    Returns:
        Texto tipo ``ts_mean(close, 20)``.
    """
    if expr.op is None:
        return str(expr.field.value)  # type: ignore[union-attr]
    inner = ", ".join(to_formula(child) for child in expr.children)
    if expr.window is not None:
        inner = f"{inner}, {expr.window}"
    return f"{expr.op.value}({inner})"


def to_dict(expr: Expr) -> dict[str, Any]:
    """Serializa el AST a JSON-valido (formato de salida del LLM).

    Args:
        expr: Arbol a serializar.

    Returns:
        Mapping ``{"field": ...}`` o ``{"op", "window"?, "children"}``.
    """
    if expr.op is None:
        return {"field": expr.field.value}  # type: ignore[union-attr]
    data: dict[str, Any] = {
        "op": expr.op.value,
        "children": [to_dict(child) for child in expr.children],
    }
    if expr.window is not None:
        data["window"] = expr.window
    return data


def parse_expr(data: Mapping[str, Any]) -> Expr:
    """Reconstruye y valida un AST desde JSON del LLM (sandbox de entrada).

    Args:
        data: JSON mapeado por el generador.

    Returns:
        AST validado equivalente (``parse_expr(to_dict(e)) == e``).

    Raises:
        ValueError: Si el JSON no es un mapping o usa operadores/campos
            desconocidos o formas invalidas.
    """
    if not isinstance(data, Mapping):
        # ValueError unico del sandbox: mining_loop captura un solo tipo de
        # excepcion ante cualquier JSON hostil del LLM.
        raise ValueError(  # noqa: TRY004
            f"WHAT: AST recibido como {type(data).__name__}, se esperaba un "
            "mapping. WHY: el generador JSON debe producir objetos. "
            "WHERE: parse_expr."
        ) from None
    if "field" in data:
        return _parse_leaf(data)
    return _parse_node(data)


def _parse_leaf(data: Mapping[str, Any]) -> Expr:
    """Construye una hoja validada desde un mapping con ``field``.

    Args:
        data: Mapping con la clave ``field``.

    Returns:
        Hoja validada.

    Raises:
        ValueError: Si el campo no pertenece al registro ``Field``.
    """
    try:
        return Expr.leaf(Field(str(data["field"])))
    except ValueError as exc:
        raise ValueError(
            f"WHAT: campo desconocido '{data['field']}'. WHY: registro "
            f"cerrado de Fields. WHERE: parse_expr ({exc})."
        ) from exc


def _parse_node(data: Mapping[str, Any]) -> Expr:
    """Construye un nodo interno validado desde un mapping con ``op``.

    Args:
        data: Mapping con ``op``, ``children`` y opcional ``window``.

    Returns:
        AST validado equivalente.

    Raises:
        ValueError: Si el operador, los hijos o la ventana son invalidos.
    """
    try:
        op = Operator(str(data.get("op", "")))
    except ValueError as exc:
        raise ValueError(
            f"WHAT: operador desconocido '{data.get('op')}'. WHY: registro "
            f"cerrado de Operator. WHERE: parse_expr ({exc})."
        ) from exc
    raw_children = data.get("children", [])
    if not isinstance(raw_children, (list, tuple)):
        # ValueError unico del sandbox (ver rama de mapping).
        raise ValueError(  # noqa: TRY004
            "WHAT: 'children' no es una lista. WHY: aridad del registro DSL. "
            "WHERE: parse_expr."
        ) from None
    children = tuple(parse_expr(child) for child in raw_children)
    window = data.get("window")
    return Expr.apply(op, *children, window=int(window) if window is not None else None)


def abstract_gene(expr: Expr) -> str:
    """Gene abstracto del AST: formula con las ventanas colapsadas a "t".

    AlphaMCTS Abs(.): ignora parametros numericos para agrupar motifs
    estructuralmente identicos (ts_mean(close, 5) y ts_mean(close, 20)
    comparten gene "ts_mean(close, t)").

    Args:
        expr: AST a abstraer.

    Returns:
        Formula canonica abstracta.
    """
    if expr.op is None:
        return str(expr.field.value)  # type: ignore[union-attr]
    inner = ", ".join(abstract_gene(child) for child in expr.children)
    if expr.op in _WINDOWED:
        inner = f"{inner}, t"
    return f"{expr.op.value}({inner})"


def subtree_similarity(a: Expr, b: Expr) -> float:
    """Jaccard sobre multiconjuntos de genes abstractos de todos los subtrees.

    Simplificacion determinista del pairwise subtree isomorphism de
    AlphaAgent: cada arbol se reduce a su multiconjunto de formulas
    abstractas (subtree propio + hojas); similitud = |A n B| / |A u B|
    con multiplicidades (min/max por gen).

    Args:
        a: Primer AST.
        b: Segundo AST.

    Returns:
        Similitud en [0, 1] (1.0 = misma estructura de motivos).
    """
    genes_a, genes_b = _subtree_genes(a), _subtree_genes(b)
    intersection = sum((genes_a & genes_b).values())
    union = sum((genes_a | genes_b).values())
    if union == 0:
        return 1.0
    return intersection / union


def forbidden_genes(corpus: Sequence[Expr], top_k: int) -> frozenset[str]:
    """Conjunto prohibido: los genes abstractos mas frecuentes del corpus.

    Args:
        corpus: Formulaes de factores existentes (zoo).
        top_k: Numero de genes a prohibir.

    Returns:
        frozenset con los ``top_k`` genes mas frecuentes (empates: orden
        de aparicion, Counter es estable).
    """
    counts: Counter[str] = Counter(abstract_gene(expr) for expr in corpus)
    return frozenset(gene for gene, _ in counts.most_common(top_k))


def violates_fsa(expr: Expr, forbidden: frozenset[str]) -> bool:
    """Detecta si el AST contiene un motif abstracto prohibido (FSA).

    Recorre TODOS los subtrees: un candidato que contenga el motif en
    cualquier nivel viola el anti-crowding.

    Args:
        expr: Candidato a evaluar.
        forbidden: Genes abstractos prohibidos.

    Returns:
        True si algun subtree tiene su gene en el conjunto prohibido.
    """
    if not forbidden:
        return False
    stack = [expr]
    while stack:
        node = stack.pop()
        if abstract_gene(node) in forbidden:
            return True
        stack.extend(node.children)
    return False


def _subtree_genes(expr: Expr) -> Counter[str]:
    """Multiconjunto de genes abstractos de todos los subtrees del AST."""
    genes: Counter[str] = Counter()
    stack = [expr]
    while stack:
        node = stack.pop()
        genes[abstract_gene(node)] += 1
        stack.extend(node.children)
    return genes
