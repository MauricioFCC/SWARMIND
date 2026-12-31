"""Plantillas @given de Hypothesis inferidas desde la firma e invariantes.

WHAT: genera codigo de tests property-based (no crash, retorno no-None, lista
acotada, determinismo, conmutatividad) a partir del AST de una funcion y de
las invariantes detectadas en su docstring. WHY: separar la inferencia de
plantillas de la ejecucion en subproceso (``pbt_stage``) mantiene ambos
modulos por debajo de 500 lineas y cada funcion <= 30 lineas (SP-18). WHERE:
lo consume ``harness.validation.pbt_stage._infer_pbt_hypotheses``.
"""

from __future__ import annotations

import ast
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

logger = logging.getLogger("harness.validation.pbt_templates")

#: Maximo de casos por hypothesis (mismo default que ``pbt_stage``).
DEFAULT_MAX_EXAMPLES = 50

#: Estrategias Hypothesis por tipo de anotacion (contenedores primero).
_HYPOTHESIS_STRATEGIES: dict[str, str] = {
    "list": "st.lists(st.integers(min_value=-100, max_value=100), max_size=20)",
    "int": "st.integers(min_value=-1000, max_value=1000)",
    "float": "st.floats(min_value=-1000.0, max_value=1000.0, allow_nan=False)",
    "str": "st.text(max_size=50)",
    "bool": "st.booleans()",
    "None": "st.none()",
}

#: Palabras clave de invariantes que sugieren retorno con valor.
_RETURN_KEYWORDS = ("devuelve", "resultado", "retorna", "mismo", "identico")
#: Palabras clave de invariantes de consistencia/determinismo.
_SAME_KEYWORDS = ("mismo", "identico", "consistente")
#: Palabras clave de invariantes de conmutatividad.
_COMMUTATIVE_KEYWORDS = ("suma", "sumar", "multiplica", "multiplicar", "conmuta")


def strategy_for_annotation(annotation: ast.expr | None) -> str:
    """Devuelve estrategia Hypothesis para una anotacion de tipo."""
    if annotation is None:
        return "st.integers(min_value=-100, max_value=100)"
    ann_name = ast.unparse(annotation).lower().replace("optional[", "").replace("]", "")
    ann_name = ann_name.replace("typing.", "").split("|")[0].strip()
    for key, strategy in _HYPOTHESIS_STRATEGIES.items():
        if key in ann_name:
            return strategy
    return "st.integers(min_value=-100, max_value=100)"


@dataclass(frozen=True)
class _TemplateContext:
    """Contexto de firma necesario para renderizar una plantilla @given.

    Attributes:
        func_name: Nombre de la funcion bajo prueba.
        params: Parametros sin ``self``.
        annotations: Annotation AST por parametro.
        settings: Linea ``@settings(...)`` comun.
    """

    func_name: str
    params: tuple[str, ...]
    annotations: Mapping[str, ast.expr | None]
    settings: str

    @property
    def args(self) -> str:
        """Argumentos posicionales separados por coma."""
        return ", ".join(self.params)

    @property
    def given_args(self) -> str:
        """Argumentos nominales ``p=_strat_i`` para ``@given``."""
        return ", ".join(f"{p}=_strat_{i}" for i, p in enumerate(self.params))

    def strategies(self) -> str:
        """Lineas que definen ``_strat_i`` segun la annotation de cada parametro."""
        return "\n".join(
            f"_strat_{i} = {strategy_for_annotation(self.annotations.get(p))}"
            for i, p in enumerate(self.params)
        )

    def build(self, test_name: str, body: Sequence[str]) -> str:
        """Construye una plantilla completa ``def test_<func>_<test_name>``."""
        lines = [
            self.strategies(),
            f"@given({self.given_args})",
            self.settings,
            f"def test_{self.func_name}_{test_name}({self.args}):",
        ]
        lines.extend(f"    {line}" for line in body)
        return "\n".join(lines) + "\n"


def infer_pbt_hypotheses(
    func_source: str,
    invariants: Sequence[str],
    max_examples: int = DEFAULT_MAX_EXAMPLES,
) -> list[str]:
    """Genera plantillas @given dirigidas por firma e invariantes."""
    tree = _parse_or_none(func_source)
    func_def = _first_function(tree)
    if func_def is None:
        return []
    ctx = _build_context(func_def, max_examples)
    text = " ".join(invariants).lower()
    hypotheses: list[str] = []
    if ctx.params:
        hypotheses.append(_no_crash(ctx))
        hypotheses.extend(_value_hypotheses(ctx, text))
        hypotheses.append(_commutative(ctx)) if _is_commutative(ctx, text) else None
    return [item for item in hypotheses if item]


def _parse_or_none(source: str) -> ast.Module | None:
    """Parsea el codigo fuente y devuelve ``None`` ante ``SyntaxError``."""
    try:
        return ast.parse(source)
    except SyntaxError as exc:
        logger.debug(
            "WHAT: fuente no parseable | WHY: %s | WHERE: _parse_or_none", exc
        )
        return None


def _first_function(tree: ast.Module | None) -> ast.FunctionDef | None:
    """Devuelve la primera funcion del arbol (o ``None``)."""
    if tree is None:
        return None
    return next(
        (node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)),
        None,
    )


def _build_context(
    func_def: ast.FunctionDef, max_examples: int
) -> _TemplateContext:
    """Extrae nombre, parametros, annotations y settings de la funcion."""
    params = tuple(arg.arg for arg in func_def.args.args if arg.arg != "self")
    annotations = {
        arg.arg: arg.annotation
        for arg in func_def.args.args
        if arg.arg != "self"
    }
    settings = (
        f"@settings(max_examples={max_examples}, deadline=None, derandomize=True)"
    )
    return _TemplateContext(func_def.name, params, annotations, settings)


def _no_crash(ctx: _TemplateContext) -> str:
    """Plantilla ``no_crash``: la funcion no lanza con entradas validas."""
    return ctx.build(
        "no_crash",
        [
            "'''Invariante: la función no lanza excepción inesperada.'''",
            f"{ctx.func_name}({ctx.args})",
        ],
    )


def _value_hypotheses(ctx: _TemplateContext, text: str) -> list[str]:
    """Plantillas de retorno no-None, lista acotada y determinismo."""
    hypotheses: list[str] = []
    if any(kw in text for kw in _RETURN_KEYWORDS):
        hypotheses.append(_returns_value(ctx))
    if _mentions_list(ctx, text):
        hypotheses.append(_output_list(ctx))
    if any(kw in text for kw in _SAME_KEYWORDS):
        hypotheses.append(_deterministic(ctx))
    return hypotheses


def _returns_value(ctx: _TemplateContext) -> str:
    """Plantilla ``returns_value``: el resultado no es ``None``."""
    return ctx.build(
        "returns_value",
        [
            "'''Invariante: la función devuelve un resultado (no None).'''",
            f"result = {ctx.func_name}({ctx.args})",
            "assert result is not None, 'Function returned None'",
        ],
    )


def _mentions_list(ctx: _TemplateContext, text: str) -> bool:
    """Indica si el retorno o nombre sugieren una lista."""
    words = ("list", "filter", "sort", "get_")
    return (
        "list" in text
        or "lista" in text
        or any(word in ctx.func_name.lower() for word in words)
    )


def _output_list(ctx: _TemplateContext) -> str:
    """Plantilla ``output_list``: el resultado es una lista acotada."""
    return ctx.build(
        "output_list",
        [
            "'''Invariante: el resultado es una lista acotada.'''",
            f"result = {ctx.func_name}({ctx.args})",
            "assert isinstance(result, list), 'Result is not a list'",
            "assert len(result) <= 50, 'List too large'",
        ],
    )


def _deterministic(ctx: _TemplateContext) -> str:
    """Plantilla ``deterministic``: misma entrada, mismo resultado."""
    return ctx.build(
        "deterministic",
        [
            "'''Invariante: mismo resultado para la misma entrada.'''",
            f"first = {ctx.func_name}({ctx.args})",
            f"second = {ctx.func_name}({ctx.args})",
            "assert first == second, 'Non-deterministic result'",
        ],
    )


def _is_commutative(ctx: _TemplateContext, text: str) -> bool:
    """Indica si hay 2 parametros y la invariante es conmutativa."""
    return len(ctx.params) == 2 and any(kw in text for kw in _COMMUTATIVE_KEYWORDS)


def _commutative(ctx: _TemplateContext) -> str:
    """Plantilla ``commutative``: ``f(a, b) == f(b, a)``."""
    a, b = ctx.params
    lines = [
        ctx.strategies(),
        "@given(a=_strat_0, b=_strat_1)",
        ctx.settings,
        f"def test_{ctx.func_name}_commutative({a}, {b}):",
        f"    '''Invariante: {ctx.func_name}(a, b) == {ctx.func_name}(b, a).'''",
        f"    assert {ctx.func_name}({a}, {b}) == {ctx.func_name}({b}, {a}), \\",
        "        'Non-commutative result'",
    ]
    return "\n".join(lines) + "\n"


__all__ = ["infer_pbt_hypotheses", "strategy_for_annotation"]
