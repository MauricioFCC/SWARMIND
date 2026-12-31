"""skill_contract.py — Contratos SDD para skills (ADR-0048).

Define el modelo formal de un skill como componente con contrato:
``SKILL.spec.json`` con contract (schemas de entrada/salida),
preconditions/postconditions e invariantes, mas un failing_test
alineado con la "Ley de Hierro" de ADR-0047 (NO SKILL WITHOUT A
FAILING TEST FIRST).

El orchestrator puede validar el contrato antes de componer o
ejecutar un skill, rechazando invocaciones que no cumplan las
precondiciones (specs enforced, no advisory).

Uso:
    contract = load_skill_contract(Path(".opencode/skills/atdd-spec"))
    errors = validate_contract(contract)   # [] si es valido
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Constantes (MAG)
# ---------------------------------------------------------------------------
_SPEC_FILENAME = "SKILL.spec.json"
_SPEC_VERSION = "1.0.0"
_MAX_DESCRIPTION_CHARS = 256

#: Raiz del repositorio (para failing_test repo-relativos).
_REPO_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class SkillContract:
    """Contrato formal SDD de un skill (fuente unica de verdad).

    Attributes:
        name: Nombre del skill (coincide con el directorio).
        version: Version semver del contrato.
        description: Descripcion breve del contrato.
        contract: Schemas de entrada (input) y salida (output).
        preconditions: Condiciones que deben cumplirse antes de ejecutar.
        postconditions: Condiciones que deben cumplirse despues de ejecutar.
        failing_test: Ruta del test que debe fallar inicialmente.
        invariants: Propiedades que deben mantenerse durante la ejecucion.
    """

    name: str
    version: str = _SPEC_VERSION
    description: str = ""
    contract: dict[str, object] = field(default_factory=dict)
    preconditions: tuple[str, ...] = ()
    postconditions: tuple[str, ...] = ()
    failing_test: str = ""
    invariants: tuple[str, ...] = ()


def _parse_spec_json(spec_path: Path) -> dict[str, Any]:
    """Lee y parsea el JSON del contrato con errores legibles.

    Args:
        spec_path: Ruta del archivo SKILL.spec.json.

    Returns:
        Objeto JSON ya parseado.

    Raises:
        ValueError: Si el JSON es invalido.
        TypeError: Si el JSON no es un objeto.
    """
    try:
        raw = json.loads(spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"WHAT: SKILL.spec.json no es JSON valido en {spec_path}"
            f"WHY: {exc.msg} en linea {exc.lineno} columna {exc.colno}"
            f"WHERE: load_skill_contract() <- {spec_path}"
        ) from exc
    if not isinstance(raw, dict):
        raise TypeError(
            f"WHAT: SKILL.spec.json debe ser un objeto JSON"
            f"WHY: se recibio {type(raw).__name__}"
            f"WHERE: load_skill_contract() <- {spec_path}"
        )
    return raw


def _validate_required_spec_keys(raw: dict[str, Any], spec_path: Path) -> None:
    """Valida que el contrato incluya las claves obligatorias.

    Args:
        raw: Objeto JSON del contrato.
        spec_path: Ruta del spec (para el mensaje de error).

    Raises:
        ValueError: Si falta alguna clave obligatoria.
    """
    required = ("name", "preconditions", "postconditions", "failing_test")
    missing = [key for key in required if key not in raw]
    if missing:
        raise ValueError(
            f"WHAT: campos obligatorios ausentes en {spec_path}: {missing}"
            f"WHY: el contrato SDD exige pre/postcondiciones y failing_test"
            f"WHERE: load_skill_contract() <- {spec_path}"
        )


def _build_contract(raw: dict[str, Any]) -> SkillContract:
    """Construye un SkillContract a partir del dict JSON ya validado.

    Args:
        raw: Dict con los campos del SKILL.spec.json.

    Returns:
        SkillContract con los campos convertidos a sus tipos finales.
    """
    contract_data = raw.get("contract", {})
    return SkillContract(
        name=str(raw["name"]),
        version=str(raw.get("version", _SPEC_VERSION)),
        description=str(raw.get("description", "")),
        contract=contract_data if isinstance(contract_data, dict) else {},
        preconditions=tuple(str(item) for item in raw["preconditions"]),
        postconditions=tuple(str(item) for item in raw["postconditions"]),
        failing_test=str(raw["failing_test"]),
        invariants=tuple(str(item) for item in raw.get("invariants", ())),
    )


def load_skill_contract(skill_dir: Path) -> SkillContract | None:
    """Carga y parsea SKILL.spec.json de un directorio de skill.

    Args:
        skill_dir: Directorio del skill (.opencode/skills/<name>).

    Returns:
        SkillContract si el archivo existe y es JSON valido, None si no
        existe el spec (el skill usa el modelo legacy sin contrato).

    Raises:
        ValueError: Si el JSON es invalido o faltan campos obligatorios
            (name, preconditions, postconditions, failing_test).
        TypeError: Si el JSON no es un objeto (tipo invalido).
    """
    spec_path = skill_dir / _SPEC_FILENAME
    if not spec_path.exists():
        return None
    raw = _parse_spec_json(spec_path)
    _validate_required_spec_keys(raw, spec_path)
    return _build_contract(raw)


def _resolve_failing_test(skill_dir: Path, failing_test: str) -> Path:
    """Resuelve la ruta del failing_test (skill-relativa o repo-relativa).

    Args:
        skill_dir: Directorio del skill.
        failing_test: Ruta declarada (puede incluir ``::nodo``).

    Returns:
        Ruta absoluta en disco (skill-relativa si existe; si no, repo-relativa).
    """
    path_part = failing_test.split("::", 1)[0]
    candidate = skill_dir / path_part
    return candidate if candidate.exists() else _REPO_ROOT / path_part


def _description_and_conditions_errors(
    contract: SkillContract, skill_dir: Path
) -> list[str]:
    """Valida descripcion, precondiciones y postcondiciones del contrato.

    Args:
        contract: Contrato a validar.
        skill_dir: Directorio del skill.

    Returns:
        Lista de errores encontrados en esos campos.
    """
    errors: list[str] = []
    if len(contract.description) > _MAX_DESCRIPTION_CHARS:
        errors.append(
            f"{skill_dir.name}: spec description excede {_MAX_DESCRIPTION_CHARS} chars"
        )
    if not contract.preconditions:
        errors.append(f"{skill_dir.name}: spec sin preconditions (obligatorias)")
    if not contract.postconditions:
        errors.append(f"{skill_dir.name}: spec sin postconditions (obligatorias)")
    return errors


def _failing_test_errors(contract: SkillContract, skill_dir: Path) -> list[str]:
    """Valida la declaracion y existencia del failing_test del contrato.

    Args:
        contract: Contrato a validar.
        skill_dir: Directorio del skill.

    Returns:
        Lista de errores encontrados en failing_test.
    """
    if not contract.failing_test:
        return [f"{skill_dir.name}: spec sin failing_test (Ley de Hierro ADR-0047)"]
    if not _resolve_failing_test(skill_dir, contract.failing_test).exists():
        return [(
            f"{skill_dir.name}: failing_test {contract.failing_test!r} no existe "
            f"(debe fallar inicialmente, luego el skill lo hace pasar)"
        )]
    return []


def validate_contract(contract: SkillContract | None, skill_dir: Path) -> list[str]:
    """Valida la estructura de un contrato SDD.

    Args:
        contract: Contrato cargado (None si el skill no tiene spec).
        skill_dir: Directorio del skill (para verificar failing_test).

    Returns:
        Lista de errores (vacia si el contrato es valido o no existe).
    """
    if contract is None:
        return []
    errors: list[str] = []
    if not contract.name:
        errors.append(f"{skill_dir.name}: spec 'name' vacio")
    errors.extend(_description_and_conditions_errors(contract, skill_dir))
    errors.extend(_failing_test_errors(contract, skill_dir))
    contract_dict = contract.contract
    if "input" not in contract_dict or "output" not in contract_dict:
        errors.append(
            f"{skill_dir.name}: spec contract debe tener claves 'input' y 'output'"
        )
    return errors