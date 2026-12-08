"""Tests de la taxonomía de causa en el Failure Registry (system design, lección 3).

Contrato:
  - `CauseClass` distingue hardware/software/personas/código IA;
  - `FailureRecord` es retrocompatible: sin campo → `software`;
  - `record()` acepta enum o string y persiste el valor;
  - un valor desconocido falla con WHAT/WHY/WHERE (ERR/FST).

Mutantes esperados: quitar el default o ignorar el campo en `to_dict` rompe el
roundtrip.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from harness.failure_registry.registry import (
    CauseClass,
    FailureRecord,
    FailureRegistry,
    FailureType,
    Severity,
)

BASE = {
    "id": "20261208T000000-0001",
    "timestamp": "2026-12-08T00:00:00+00:00",
    "task": "reproducir bug",
    "error_msg": "boom",
    "root_cause": "premisa falsa",
    "resolution": "fix",
    "skill_derived": "",
}


def _record(**overrides: object) -> FailureRecord:
    """Construye un FailureRecord válido con overrides.

    Args:
        **overrides: Campos a sobrescribir.

    Returns:
        Registro construido.
    """
    data = {
        **BASE,
        "failure_type": FailureType.RUNTIME,
        "severity": Severity.MEDIUM,
        **overrides,
    }
    return FailureRecord(**data)


def test_default_cause_is_software() -> None:
    """La causa por defecto es software (retrocompatible)."""
    assert _record().cause_class is CauseClass.SOFTWARE


def test_to_dict_serializes_value() -> None:
    """`to_dict` emite el valor string de la causa."""
    data = _record(cause_class=CauseClass.AI_CODE).to_dict()
    assert data["cause_class"] == "ai-code"


def test_from_dict_legacy_defaults_to_software() -> None:
    """Un JSONL viejo sin `cause_class` se carga como software."""
    data = _record().to_dict()
    data.pop("cause_class")
    assert FailureRecord.from_dict(data).cause_class is CauseClass.SOFTWARE


def test_from_dict_invalid_cause_raises() -> None:
    """Una causa desconocida falla con WHAT/WHY/WHERE."""
    data = _record().to_dict()
    data["cause_class"] = "extraterrestre"
    with pytest.raises(ValueError) as excinfo:
        FailureRecord.from_dict(data)
    assert "WHAT:" in str(excinfo.value)


def test_registry_persists_cause(tmp_path: Path) -> None:
    """`record()` persiste la causa y se relee del JSONL."""
    path = tmp_path / "failures.jsonl"
    registry = FailureRegistry(path=path)
    registry.record(
        task="prompt roto por agente",
        failure_type="runtime",
        error_msg="boom",
        root_cause="codigo IA plausible pero incorrecto",
        resolution="check determinista",
        cause_class="ai-code",
    )

    reloaded = FailureRegistry(path=path)
    assert reloaded.get_all()[0].cause_class is CauseClass.AI_CODE
    payload = json.loads(path.read_text(encoding="utf-8").splitlines()[0])
    assert payload["cause_class"] == "ai-code"


def test_registry_rejects_invalid_cause(tmp_path: Path) -> None:
    """`record()` valida la causa y falla cerrado."""
    registry = FailureRegistry(path=tmp_path / "failures.jsonl")
    with pytest.raises(ValueError) as excinfo:
        registry.record(
            task="x",
            failure_type="runtime",
            error_msg="m",
            root_cause="r",
            resolution="s",
            cause_class="magia",
        )
    assert "WHERE:" in str(excinfo.value)
