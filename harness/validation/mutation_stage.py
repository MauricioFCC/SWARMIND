"""
Mutation Testing Stage — CDBench-style mutation testing for LLM-generated code
(ADR-0041 H3: durable execution & gate enforcement).

Inspirado en CDBench (Springer 2026-06-13): zero-sum 'Code Defenders' game donde
el attacker muta un fragmento de código y el defensor crea una assertion/test que
lo mata. Reporta 'kill rate' quantitativo para cada ronda de code generation.

Flujo Swarmind (oraculo mecanico, nunca un LLM juzgando a otro):
  1. Agent genera código Python.
  2. Mutation stage muta N variantes del código (operadores aritmeticos,
     comparacion, booleanos, literales) aplicando la mutacion REAL al AST.
  3. Se ejecuta el test del usuario (o un differential test de stdout) contra
     cada mutante en subprocess aislado con timeout.
  4. Test pasa sobre el original y falla sobre el mutante -> 'mutante muerto' (kill).
  5. Test pasa sobre ambos -> 'mutante sobreviviente' (escape).
  6. Kill rate = mutantes muertos / total mutantes.

Seguridad (SEG): NUNCA se usa exec()/eval() en el proceso principal; cada
mutante se ejecuta en subprocess aislado desde un archivo temporal
(tempfile.TemporaryDirectory), nunca /tmp hardcodeado (ADR-0035 paths portables).

Referencias:
  - CDBench: 2,636 mutated variants, 9 languages. LLM verification rate 10.20%.
  - Swarmind mutation strategy: reduce detection rate 71.04% → 39.81%.
  - PROBE/AdverTest: adversarial testing loop generator↔validator.
"""

from __future__ import annotations

import ast
import logging
import random
import tempfile
from pathlib import Path
from typing import Any

from harness.validation.sandbox_executor import SandboxExecutor

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constantes (sin magic numbers)
# ---------------------------------------------------------------------------

# Maximo de tipos de mutacion probados por nodo (0..5)
MAX_MUTATION_TYPES: int = 6

# Semilla fija de la mutacion: sin ella `random` elige operadores distintos
# en cada corrida (local vs CI) y el kill rate deja de ser reproducible.
MUTATION_SEED: int = 0x5EED

# Timeout de ejecucion de cada mutante (segundos). Holgado para tolerar el
# arranque/pull del contenedor docker en backend aislado.
EXEC_TIMEOUT_S: float = 30.0

# Operadores aritmeticos alternativos al mutar un BinOp
ARITHMETIC_ALTERNATIVES: tuple[str, ...] = ("+", "-", "*", "/", "%")

# Mapeo de operadores de comparacion mutados
COMPARE_MUTATIONS: dict[type, tuple[Any, ...]] = {
    ast.Eq: (ast.NotEq(), ast.Lt(), ast.Gt()),
    ast.NotEq: (ast.Eq(),),
    ast.Lt: (ast.Gt(), ast.LtE(), ast.GtE()),
    ast.LtE: (ast.Gt(), ast.Lt()),
    ast.Gt: (ast.Lt(), ast.GtE(), ast.LtE()),
    ast.GtE: (ast.Lt(), ast.Gt()),
}

# ---------------------------------------------------------------------------
# Tipos de nodos mutables
# ---------------------------------------------------------------------------

MUTABLE_NODE_TYPES: tuple[type[ast.AST], ...] = (
    ast.BinOp,     # operacion binaria (a + b)
    ast.Compare,   # comparacion (a > b)
    ast.BoolOp,    # and / or
    ast.UnaryOp,   # not, -x
    ast.Constant,  # literal (1, "hola", True)
)


def _mutate_node(
    node: ast.AST,
    mutation_idx: int,
    rng: random.Random | None = None,
) -> ast.AST | None:
    """Aplica una mutacion REAL a un nodo AST segun su tipo.

    Args:
        node: Nodo AST original a mutar.
        mutation_idx: Indice de tipo de mutacion (0..5).
        rng: Generador aleatorio inyectado; si es None usa `MUTATION_SEED`.
    Returns:
        Nodo mutado, o None si este tipo de mutacion no aplica al nodo.
    """
    if rng is None:
        rng = random.Random(MUTATION_SEED)
    mut_type = mutation_idx % MAX_MUTATION_TYPES
    if mut_type == 0 and isinstance(node, ast.BinOp):
        return _mutate_binop(node, rng)
    if mut_type == 1 and isinstance(node, ast.Compare):
        return _mutate_compare(node, rng)
    if mut_type == 2 and isinstance(node, ast.BoolOp):
        return _mutate_boolop(node)
    if mut_type == 3 and isinstance(node, ast.UnaryOp):
        return _mutate_unaryop(node)
    if mut_type == 4 and isinstance(node, ast.Constant):
        return _mutate_constant(node, rng)
    return None


def _mutate_binop(node: ast.BinOp, rng: random.Random) -> ast.AST | None:
    """Muta un ``BinOp`` cambiando su operador aritmetico."""
    current = _binop_symbol(node.op)
    alternatives = [op for op in ARITHMETIC_ALTERNATIVES if op != current]
    if not alternatives:
        return None
    return ast.BinOp(left=node.left, op=_make_binop(rng.choice(alternatives)), right=node.right)


def _mutate_compare(node: ast.Compare, rng: random.Random) -> ast.AST | None:
    """Muta un ``Compare`` cambiando su primer operador."""
    if not node.ops:
        return None
    alternatives = COMPARE_MUTATIONS.get(type(node.ops[0]))
    if not alternatives:
        return None
    new_ops = list(node.ops)
    new_ops[0] = rng.choice(alternatives)
    return ast.Compare(left=node.left, ops=new_ops, comparators=node.comparators)


def _mutate_boolop(node: ast.BoolOp) -> ast.AST:
    """Muta un ``BoolOp`` alternando ``and``/``or``."""
    new_op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    return ast.BoolOp(op=new_op, values=node.values)


def _mutate_unaryop(node: ast.UnaryOp) -> ast.AST:
    """Muta un ``UnaryOp`` alternando ``not``/negativo."""
    new_op = ast.USub() if isinstance(node.op, ast.Not) else ast.Not()
    return ast.UnaryOp(op=new_op, operand=node.operand)


def _mutate_constant(node: ast.Constant, rng: random.Random) -> ast.AST | None:
    """Muta un literal booleano o numerico."""
    val = node.value
    if isinstance(val, bool):
        new_val = not val
    elif isinstance(val, (int, float)):
        new_val = val + rng.choice((-1, 1))
    else:
        new_val = val
    if new_val == val:
        return None
    return ast.Constant(value=new_val)


def _binop_symbol(op_node: ast.operator) -> str:
    """Devuelve el simbolo del operador binario ("+", "-", ...)."""
    symbols: dict[type[ast.operator], str] = {
        ast.Add: "+",
        ast.Sub: "-",
        ast.Mult: "*",
        ast.Div: "/",
        ast.Mod: "%",
    }
    return symbols.get(type(op_node), "+")


def _make_binop(op_name: str) -> ast.operator:
    """Crea un nodo ast.operator a partir de un nombre de operador.

    Args:
        op_name: Nombre del operador ("+", "-", "*", "/", "%").

    Returns:
        Nodo ast.operator correspondiente.
    """
    operators: dict[str, type[ast.operator]] = {
        "+": ast.Add,
        "-": ast.Sub,
        "*": ast.Mult,
        "/": ast.Div,
        "%": ast.Mod,
    }
    cls = operators.get(op_name, ast.Add)
    return cls()  # type: ignore[no-any-return]


def _replace_node(tree: ast.Module, original: ast.AST, replacement: ast.AST) -> None:
    """Reemplaza un nodo por su mutante dentro del árbol (mutacion real).

    Recorre el arbol y sustituye la primera ocurrencia idéntica del nodo
    original por el reemplazo. Al ser nodos con la misma identidad por
    estructura, se usa el parent tracking via ast.walk + filtrado por tipo.

    Args:
        tree: Arbol AST del codigo fuente.
        original: Nodo a reemplazar.
        replacement: Nodo mutado que lo sustituye.
    """
    for parent in ast.walk(tree):
        for field_name, field_value in ast.iter_fields(parent):
            if field_value is original:
                setattr(parent, field_name, replacement)
                return
            if isinstance(field_value, list):
                for i, item in enumerate(field_value):
                    if item is original:
                        field_value[i] = replacement
                        return


def mutate_source(
    source: str,
    num_mutants: int = 5,
    seed: int = MUTATION_SEED,
) -> list[str]:
    """
    Genera N variantes mutadas REALES del codigo fuente Python.

    Aplica cada mutacion al AST (reemplazo real del nodo) y re-serializa el
    arbol mutado. Los mutantes resultantes SIEMPRE difieren del original.
    La seleccion de nodos y de operadores usa un RNG sembrado (`seed`) para
    que el conjunto de mutantes sea DETERMINISTA y reproducible entre
    local y CI.

    Args:
        source: Código fuente Python (string).
        num_mutants: Numero de mutantes a generar (default 5).
        seed: Semilla del generador aleatorio (default `MUTATION_SEED`).

    Returns:
        Lista de strings con codigo mutado (diferente del original).

    Raises:
        ValueError: Si source está vacío o no es str.
    """
    _validate_source(source)
    tree = _parse_source(source)
    if tree is None:
        return []
    return _generate_mutants(tree, source, num_mutants, seed)


def _validate_source(source: str) -> None:
    """Valida que el codigo fuente sea un string no vacio."""
    if not isinstance(source, str) or not source.strip():
        raise ValueError(
            "source must be a non-empty string. WHY: Sin codigo fuente no hay nodos que mutar. "
            "WHERE: mutation_stage.mutate_source"
        )


def _parse_source(source: str) -> ast.Module | None:
    """Parsea el codigo fuente y devuelve el AST o ``None`` si falla."""
    try:
        return ast.parse(source)
    except SyntaxError as e:
        logger.error("Invalid Python source for mutation (WHAT=parse_error WHY=%s WHERE=mutate_source)", e)
        return None


def _generate_mutants(
    tree: ast.Module, source: str, num_mutants: int, seed: int
) -> list[str]:
    """Genera mutantes deterministas del arbol AST dado."""
    mutable_nodes = [n for n in ast.walk(tree) if isinstance(n, MUTABLE_NODE_TYPES)]
    if not mutable_nodes:
        logger.warning("No mutable nodes found in source")
        return []
    mutants: list[str] = []
    seen: set[str] = set()
    rng = random.Random(seed)
    sampled_nodes = rng.sample(mutable_nodes, min(len(mutable_nodes), num_mutants))
    for original_node in sampled_nodes:
        new_source = _mutant_for_node(tree, original_node, rng, source, seen)
        if new_source is not None:
            seen.add(new_source)
            mutants.append(new_source)
    return mutants


def _mutant_for_node(
    tree: ast.Module,
    original_node: ast.AST,
    rng: random.Random,
    source: str,
    seen: set[str],
) -> str | None:
    """Busca el primer mutante valido para un nodo original."""
    for mut_idx in range(MAX_MUTATION_TYPES):
        mutated = _mutate_node(original_node, mut_idx, rng)
        if mutated is None:
            continue
        new_source = _apply_mutation(tree, original_node, mutated)
        if new_source is None:
            continue
        if new_source != source and new_source not in seen:
            return new_source
    return None


def _apply_mutation(
    tree: ast.Module, original_node: ast.AST, mutated: ast.AST
) -> str | None:
    """Aplica una mutacion sobre una copia del AST y la re-serializa."""
    import copy

    tree_copy = copy.deepcopy(tree)
    original_in_copy = _find_equivalent(tree_copy, original_node)
    if original_in_copy is None:
        return None
    _replace_node(tree_copy, original_in_copy, mutated)
    try:
        return ast.unparse(ast.fix_missing_locations(tree_copy))
    except Exception as e:  # noqa: BLE001
        logger.warning(
            "Mutation unparse failed (WHAT=unparse_error WHY=%s "
            "WHERE=mutate_source)", e,
        )
        return None


def _find_equivalent(tree: ast.Module, original: ast.AST) -> ast.AST | None:
    """Localiza en la copia del arbol el nodo equivalente al original.

    Usa type + col_offset + lineno como identidad estructural estable
    (deepcopy preserva los offsets del arbol original).

    Args:
        tree: Arbol AST copiado.
        original: Nodo original (del arbol sin copiar).

    Returns:
        Nodo equivalente en el arbol copiado, o None.
    """
    target = (type(original), getattr(original, "lineno", None),
              getattr(original, "col_offset", None))
    for node in ast.walk(tree):
        if (
            type(node) is target[0]
            and getattr(node, "lineno", None) == target[1]
            and getattr(node, "col_offset", None) == target[2]
        ):
            return node
    return None


def _run_in_subprocess(code: str) -> tuple[int, str]:
    """Ejecuta codigo Python en sandbox aislado desde archivo temporal.

    El script (codigo generado por LLM) se ejecuta via `SandboxExecutor`
    (docker endurecido si esta disponible; subprocess con entorno limpio y
    rlimits best-effort si no). Nunca lanza: un timeout se reporta como
    returncode 124.

    Args:
        code: Codigo Python completo (source + test).

    Returns:
        (returncode, stdout+stderr combinado). Timeout -> returncode 124.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        script_path = Path(tmp_dir) / "mutant_check.py"
        script_path.write_text(code, encoding="utf-8")
        result = SandboxExecutor().run_script(script_path, timeout_s=EXEC_TIMEOUT_S)
        return result.returncode, (result.stdout + result.stderr)


def _compose_mutant_code(mutant_source: str, test_source: str | None) -> str:
    """Compone el codigo del mutante con el test si fue provisto."""
    if test_source:
        return f"{mutant_source}\n\n# === TEST ===\n{test_source}\n"
    return mutant_source


def _empty_mutation_report() -> dict[str, Any]:
    """Construye el reporte cuando no se pudieron generar mutantes."""
    return {
        "kill_rate": 0.0,
        "total_mutants": 0,
        "killed_mutants": 0,
        "escaped_mutants": 0,
        "mutant_details": [],
        "note": "No se pudieron generar mutantes.",
    }


def _evaluate_mutant(
    mutant_idx: int,
    mutant_source: str,
    test_source: str | None,
    baseline_rc: int,
    baseline_out: str,
) -> tuple[dict[str, Any], bool]:
    """Ejecuta un mutante y retorna su detalle y si fue muerto."""
    mutant_code = _compose_mutant_code(mutant_source, test_source)
    error_msg = ""
    try:
        mut_rc, mut_out = _run_in_subprocess(mutant_code)
    except Exception as e:  # noqa: BLE001
        killed_flag = True
        error_msg = f"{type(e).__name__}: {e}"[:100]
    else:
        if test_source:
            killed_flag = baseline_rc == 0 and mut_rc != 0
        else:
            killed_flag = baseline_out != mut_out
    truncated = mutant_source[:100] + (
        "..." if len(mutant_source) > 100 else ""
    )
    detail = {
        "mutant_idx": mutant_idx,
        "killed": killed_flag,
        "mutant_source": truncated,
        "error": error_msg,
    }
    return detail, killed_flag


def _collect_mutation_results(
    mutants: list[str],
    test_source: str | None,
    baseline_rc: int,
    baseline_out: str,
) -> tuple[int, int, list[dict[str, Any]]]:
    """Evalua todos los mutantes y retorna conteos y detalles."""
    killed = 0
    escaped = 0
    details: list[dict[str, Any]] = []
    for i, mutant_source in enumerate(mutants):
        detail, killed_flag = _evaluate_mutant(
            i, mutant_source, test_source, baseline_rc, baseline_out
        )
        details.append(detail)
        if killed_flag:
            killed += 1
        else:
            escaped += 1
    return killed, escaped, details


def _build_mutation_report(
    killed: int,
    escaped: int,
    total: int,
    details: list[dict[str, Any]],
) -> dict[str, Any]:
    """Construye el diccionario final del reporte de mutacion."""
    return {
        "kill_rate": killed / total if total > 0 else 0.0,
        "total_mutants": total,
        "killed_mutants": killed,
        "escaped_mutants": escaped,
        "mutant_details": details,
    }


def _log_mutation_stage(
    agent_name: str,
    report: dict[str, Any],
    killed: int,
    total: int,
) -> None:
    """Loguea el resumen final del stage de mutacion."""
    logger.info(
        "Agent %s mutation stage complete: kill_rate=%.2f (%d/%d killed)",
        agent_name,
        report["kill_rate"],
        killed,
        total,
    )


def run_mutation_stage(
    source: str,
    agent_name: str,
    num_mutants: int = 5,
    test_source: str | None = None,
) -> dict[str, Any]:
    """Ejecuta el stage de mutation testing sobre el codigo generado."""
    logger.info(
        "Running mutation stage for agent=%s (mutants=%d)", agent_name, num_mutants
    )
    mutants = mutate_source(source, num_mutants)
    total = len(mutants)
    if total == 0:
        return _empty_mutation_report()
    baseline_code = _compose_mutant_code(source, test_source)
    baseline_rc, baseline_out = _run_in_subprocess(baseline_code)
    killed, escaped, details = _collect_mutation_results(
        mutants, test_source, baseline_rc, baseline_out
    )
    report = _build_mutation_report(killed, escaped, total, details)
    _log_mutation_stage(agent_name, report, killed, total)
    return report
