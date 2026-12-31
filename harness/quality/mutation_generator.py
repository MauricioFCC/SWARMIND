"""Generador determinista de mutantes AST para la poblacion long-standing.

WHAT: transforma el AST de un modulo Python en una lista ordenada y estable de
mutantes reales (operadores de comparacion, aritmeticos, booleanos, unarios,
constantes, asignaciones aumentadas y retornos). WHY: SP-17 necesita una
poblacion reproducible e independiente de mutmut (que exige ``fork`` y no
corre en Windows nativo); cada mutante se identifica por archivo + posicion +
operador + huella del fragmento original para detectar ``stale``. WHERE: lo
consumen ``harness.quality.mutation_population`` y
``scripts/mutation_population.py``.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import logging
from dataclasses import dataclass

logger = logging.getLogger("harness.quality.mutation_generator")

#: Mapa de comparaciones mutables (una sustitucion canonica por operador).
_COMPARE_MAP: dict[type[ast.cmpop], type[ast.cmpop]] = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
}

#: Mapa de operadores binarios mutables (clave y reemplazo).
_BINOP_MAP: dict[type[ast.operator], type[ast.operator]] = {
    ast.Add: ast.Sub,
    ast.Sub: ast.Add,
    ast.Mult: ast.Div,
    ast.Div: ast.Mult,
    ast.Mod: ast.Div,
    ast.FloorDiv: ast.Mult,
}


@dataclass(frozen=True)
class GeneratedMutant:
    """Mutante generado en memoria (metadatos + fuente mutada).

    Attributes:
        id: Identificador estable y legible del mutante.
        file: Ruta relativa POSIX del archivo fuente.
        package: Paquete de mutacion al que pertenece el archivo.
        line: Linea 1-based del nodo mutado.
        col: Columna 0-based del nodo mutado.
        end_line: Linea final del nodo mutado.
        end_col: Columna final del nodo mutado.
        operator: Operador aplicado (p. ej. ``compare:Eq->NotEq``).
        snippet_hash: SHA-256 corto del fragmento original del nodo.
        source: Codigo Python completo del mutante (no se persiste en JSON).
    """

    id: str
    file: str
    package: str
    line: int
    col: int
    end_line: int
    end_col: int
    operator: str
    snippet_hash: str
    source: str

    def metadata(self) -> dict[str, object]:
        """Devuelve los metadatos persistibles del mutante (sin ``source``)."""
        return {
            "id": self.id,
            "file": self.file,
            "package": self.package,
            "line": self.line,
            "col": self.col,
            "end_line": self.end_line,
            "end_col": self.end_col,
            "operator": self.operator,
            "snippet_hash": self.snippet_hash,
        }


def generate_mutants(
    source: str, rel_file: str, package: str
) -> list[GeneratedMutant]:
    """Genera todos los mutantes AST de un modulo de forma determinista.

    Args:
        source: Codigo fuente Python valido del modulo.
        rel_file: Ruta relativa POSIX usada en el id del mutante.
        package: Paquete de mutacion (p. ej. ``harness/kernel``).

    Returns:
        Lista ordenada por ``(file, line, col, operator, id)``; vacia si no
        hay nodos mutables o el codigo no parsea (sin lanzar).
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    targets = _collect_targets(tree)
    mutants: list[GeneratedMutant] = []
    seen_ids: set[str] = set()
    for node in targets:
        mutant = _mutant_for_node(tree, node, source, rel_file, package, seen_ids)
        if mutant is not None:
            mutants.append(mutant)
    return sorted(
        mutants,
        key=lambda item: (item.file, item.line, item.col, item.operator, item.id),
    )


def _collect_targets(tree: ast.AST) -> list[ast.AST]:
    """Recolecta y ordena los nodos mutables del arbol.

    Args:
        tree: Modulo AST parseado.

    Returns:
        Lista de nodos ordenada por posicion y tipo (sin duplicados).
    """
    types = (
        ast.Compare,
        ast.BinOp,
        ast.BoolOp,
        ast.UnaryOp,
        ast.Constant,
        ast.AugAssign,
        ast.Return,
    )
    nodes = [node for node in ast.walk(tree) if isinstance(node, types)]
    unique = {id(node): node for node in nodes}
    return sorted(
        unique.values(),
        key=lambda node: (
            getattr(node, "lineno", 0),
            getattr(node, "col_offset", 0),
            getattr(node, "end_lineno", 0),
            getattr(node, "end_col_offset", 0),
            type(node).__name__,
        ),
    )


def _mutant_for_node(
    tree: ast.Module,
    node: ast.AST,
    source: str,
    rel_file: str,
    package: str,
    seen_ids: set[str],
) -> GeneratedMutant | None:
    """Construye un mutante para un nodo (``None`` si no aplica)."""
    mutation = _build_mutation(node)
    if mutation is None:
        return None
    label, replacement = mutation
    mutated = _mutated_source(tree, node, replacement)
    if mutated is None or mutated == source:
        return None
    return _make_mutant(
        node, source, mutated, label, rel_file, package, seen_ids
    )


def _mutated_source(
    tree: ast.Module, node: ast.AST, replacement: ast.AST
) -> str | None:
    """Aplica el reemplazo al copia del arbol y devuelve la fuente mutada.

    Args:
        tree: Arbol original (no se muta).
        node: Nodo objetivo.
        replacement: Nodo sustituto.

    Returns:
        Codigo mutado, o ``None`` si el nodo no se encuentra o no se puede
        desparsear (se loguea el motivo, sin except silencioso).
    """
    tree_copy = copy.deepcopy(tree)
    target = _find_equivalent(tree_copy, node)
    if target is None or not _replace_node(tree_copy, target, replacement):
        return None
    try:
        return ast.unparse(ast.fix_missing_locations(tree_copy))
    except (ValueError, TypeError, RecursionError) as exc:
        logger.debug(
            "WHAT: mutante descartado | WHY: unparse fallo: %s | "
            "WHERE: _mutated_source | line=%s",
            exc,
            getattr(node, "lineno", 0),
        )
        return None


def _make_mutant(
    node: ast.AST,
    source: str,
    mutated: str,
    label: str,
    rel_file: str,
    package: str,
    seen_ids: set[str],
) -> GeneratedMutant:
    """Crea el ``GeneratedMutant`` con id estable y hash del fragmento."""
    snippet = ast.get_source_segment(source, node) or ast.unparse(node)
    snippet_hash = hashlib.sha256(snippet.strip().encode("utf-8")).hexdigest()[:12]
    line = int(getattr(node, "lineno", 0))
    col = int(getattr(node, "col_offset", 0))
    mutant_id = _unique_id(rel_file, line, col, label, snippet_hash, seen_ids)
    return GeneratedMutant(
        id=mutant_id,
        file=rel_file,
        package=package,
        line=line,
        col=col,
        end_line=int(getattr(node, "end_lineno", line) or line),
        end_col=int(getattr(node, "end_col_offset", col) or col),
        operator=label,
        snippet_hash=snippet_hash,
        source=mutated,
    )


def _unique_id(
    rel_file: str,
    line: int,
    col: int,
    label: str,
    snippet_hash: str,
    seen_ids: set[str],
) -> str:
    """Genera un id unico para el mutante y lo registra en ``seen_ids``.

    Args:
        rel_file: Ruta relativa POSIX.
        line: Linea 1-based.
        col: Columna 0-based.
        label: Etiqueta del operador.
        snippet_hash: Hash del fragmento original.
        seen_ids: Ids ya usados (se actualiza in-place).

    Returns:
        Identificador estable y unico del mutante.
    """
    base_id = f"{rel_file}:{line}:{col}:{label}:{snippet_hash[:8]}"
    mutant_id = base_id
    suffix = 2
    while mutant_id in seen_ids:
        mutant_id = f"{base_id}#{suffix}"
        suffix += 1
    seen_ids.add(mutant_id)
    return mutant_id


def _build_mutation(node: ast.AST) -> tuple[str, ast.AST] | None:
    """Devuelve ``(etiqueta, reemplazo)`` para el nodo si es mutable.

    Args:
        node: Nodo AST candidato.

    Returns:
        Tupla etiqueta/reemplazo o ``None`` si no hay mutacion aplicable.
    """
    if isinstance(node, ast.Compare):
        return _mutate_compare(node)
    if isinstance(node, ast.BinOp):
        return _mutate_binop(node)
    if isinstance(node, ast.BoolOp):
        return _mutate_boolop(node)
    if isinstance(node, ast.UnaryOp):
        return _mutate_unary(node)
    if isinstance(node, ast.AugAssign):
        return _mutate_augassign(node)
    if isinstance(node, ast.Constant):
        return _mutate_constant(node)
    if isinstance(node, ast.Return):
        return _mutate_return(node)
    return None


def _mutate_compare(node: ast.Compare) -> tuple[str, ast.AST] | None:
    """Invierte o relaja el primer operador de comparacion reconocido.

    Args:
        node: Nodo ``Compare``.

    Returns:
        Reemplazo con la comparacion mutada o ``None`` si no aplica.
    """
    if not node.ops:
        return None
    new_ops: list[ast.cmpop] = []
    changed: str | None = None
    for op in node.ops:
        replacement_cls = _COMPARE_MAP.get(type(op))
        if replacement_cls is None:
            new_ops.append(op)
            continue
        if changed is None:
            changed = f"{type(op).__name__}->{replacement_cls.__name__}"
        new_ops.append(replacement_cls())
    if changed is None:
        return None
    mutated = ast.Compare(
        left=copy.deepcopy(node.left),
        ops=new_ops,
        comparators=[copy.deepcopy(item) for item in node.comparators],
    )
    return f"compare:{changed}", ast.copy_location(mutated, node)


def _mutate_binop(node: ast.BinOp) -> tuple[str, ast.AST] | None:
    """Sustituye el operador binario por su alternativa canonica.

    Args:
        node: Nodo ``BinOp``.

    Returns:
        Reemplazo con el operador mutado o ``None`` si no aplica.
    """
    replacement_cls = _BINOP_MAP.get(type(node.op))
    if replacement_cls is None:
        return None
    mutated = ast.BinOp(
        left=copy.deepcopy(node.left),
        op=replacement_cls(),
        right=copy.deepcopy(node.right),
    )
    label = f"binop:{type(node.op).__name__}->{replacement_cls.__name__}"
    return label, ast.copy_location(mutated, node)


def _mutate_boolop(node: ast.BoolOp) -> tuple[str, ast.AST] | None:
    """Cambia ``and`` por ``or`` (o viceversa).

    Args:
        node: Nodo ``BoolOp``.

    Returns:
        Reemplazo con el operador booleano invertido.
    """
    replacement = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    mutated = ast.BoolOp(
        op=replacement,
        values=[copy.deepcopy(item) for item in node.values],
    )
    return f"boolop:{type(node.op).__name__}->{type(replacement).__name__}", (
        ast.copy_location(mutated, node)
    )


def _mutate_unary(node: ast.UnaryOp) -> tuple[str, ast.AST] | None:
    """Elimina ``not`` o invierte el signo unario.

    Args:
        node: Nodo ``UnaryOp``.

    Returns:
        Reemplazo mutado o ``None`` si el operador no aplica.
    """
    if isinstance(node.op, ast.Not):
        return "unary:Not->identity", copy.deepcopy(node.operand)
    if isinstance(node.op, ast.USub):
        mutated = ast.UnaryOp(op=ast.UAdd(), operand=copy.deepcopy(node.operand))
        return "unary:USub->UAdd", ast.copy_location(mutated, node)
    if isinstance(node.op, ast.UAdd):
        mutated = ast.UnaryOp(op=ast.USub(), operand=copy.deepcopy(node.operand))
        return "unary:UAdd->USub", ast.copy_location(mutated, node)
    return None


def _mutate_augassign(node: ast.AugAssign) -> tuple[str, ast.AST] | None:
    """Sustituye el operador de una asignacion aumentada.

    Args:
        node: Nodo ``AugAssign``.

    Returns:
        Reemplazo mutado o ``None`` si no aplica.
    """
    replacement_cls = _BINOP_MAP.get(type(node.op))
    if replacement_cls is None:
        return None
    mutated = ast.AugAssign(
        target=copy.deepcopy(node.target),
        op=replacement_cls(),
        value=copy.deepcopy(node.value),
    )
    label = f"augassign:{type(node.op).__name__}->{replacement_cls.__name__}"
    return label, ast.copy_location(mutated, node)


def _mutate_constant(node: ast.Constant) -> tuple[str, ast.AST] | None:
    """Muta booleanos y numeros; ignora strings/bytes/None y docstrings.

    Args:
        node: Nodo ``Constant``.

    Returns:
        Reemplazo con un literal distinto o ``None`` si no aplica.
    """
    value = node.value
    new_value: object
    if isinstance(value, bool):
        new_value = not value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        new_value = value + 1
    else:
        return None
    if new_value == value:
        return None
    mutated = ast.Constant(value=new_value)
    return f"constant:{value!r}->{new_value!r}", ast.copy_location(mutated, node)


def _mutate_return(node: ast.Return) -> tuple[str, ast.AST] | None:
    """Convierte un ``return valor`` en ``return None``.

    Args:
        node: Nodo ``Return``.

    Returns:
        Reemplazo ``return None`` o ``None`` si ya retorna ``None``.
    """
    if node.value is None:
        return None
    if isinstance(node.value, ast.Constant) and node.value.value is None:
        return None
    mutated = ast.Return(value=ast.Constant(value=None))
    return "return:value->None", ast.copy_location(mutated, node)


def _find_equivalent(tree: ast.AST, original: ast.AST) -> ast.AST | None:
    """Localiza en la copia el nodo equivalente por tipo y coordenadas.

    Args:
        tree: Arbol AST copiado.
        original: Nodo del arbol original.

    Returns:
        Nodo equivalente en la copia, o ``None``.
    """
    wanted = (
        type(original),
        getattr(original, "lineno", None),
        getattr(original, "col_offset", None),
        getattr(original, "end_lineno", None),
        getattr(original, "end_col_offset", None),
    )
    for candidate in ast.walk(tree):
        signature = (
            type(candidate),
            getattr(candidate, "lineno", None),
            getattr(candidate, "col_offset", None),
            getattr(candidate, "end_lineno", None),
            getattr(candidate, "end_col_offset", None),
        )
        if signature == wanted:
            return candidate
    return None


def _replace_node(tree: ast.AST, original: ast.AST, replacement: ast.AST) -> bool:
    """Sustituye ``original`` por ``replacement`` dentro del arbol.

    Args:
        tree: Arbol AST donde reemplazar.
        original: Nodo objetivo.
        replacement: Nodo sustituto.

    Returns:
        ``True`` si se encontro y reemplazo; ``False`` en caso contrario.
    """
    for parent in ast.walk(tree):
        for field_name, field_value in ast.iter_fields(parent):
            if field_value is original:
                setattr(parent, field_name, replacement)
                return True
            if isinstance(field_value, list):
                for index, item in enumerate(field_value):
                    if item is original:
                        field_value[index] = replacement
                        return True
    return False


__all__ = ["GeneratedMutant", "generate_mutants"]
