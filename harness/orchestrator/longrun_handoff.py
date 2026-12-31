"""longrun_handoff.py — estado de handoff para runs largos (SP-06).

WHAT: artefacto compacto y verificable con objetivo, ítems (done/in_progress/
blocked/todo), evidencia por ítem, siguiente acción y digest de contexto.

WHY: un agente que retoma tras compactar contexto necesita un estado externo
fiable; Anthropic documenta que el handoff explícito evita perder progreso
en runs long-running.

WHERE: research ``docs/research/frontier-2026-12-18-harness-evidence.md``;
spec ``docs/specs/harness-evidence-suite.md``.

Complejidad: O(|items|) por operación; O(chars) para el resumen compacto.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

#: Versión del schema del handoff.
SCHEMA_VERSION = 1

#: Estados permitidos de un ítem.
STATUSES: frozenset[str] = frozenset({"done", "in_progress", "blocked", "todo"})

#: Estado de un ítem del plan.
ItemStatus = Literal["done", "in_progress", "blocked", "todo"]


@dataclass(frozen=True)
class HandoffItem:
    """Ítem del plan con su evidencia.

    Args:
        item_id: Identificador único.
        title: Descripción corta.
        status: Estado del ítem.
        evidence: Referencia a evidencia verificable (obligatoria si done).
    """

    item_id: str
    title: str
    status: ItemStatus
    evidence: str = ""


@dataclass(frozen=True)
class HandoffState:
    """Estado serializable para retomar un run largo.

    Args:
        schema_version: Versión del formato.
        run_id: Identificador del run.
        objective: Objetivo de la tarea.
        iteration: Número de iteración (avanza al mutar ítems).
        items: Ítems del plan.
        next_action: Siguiente acción concreta.
        notes: Notas libres (opcionales).
        context_digest: sha256 del contenido canónico (sin notes).
    """

    schema_version: int
    run_id: str
    objective: str
    iteration: int
    items: tuple[HandoffItem, ...]
    next_action: str
    notes: str = ""
    context_digest: str = ""


def _items_payload(items: Sequence[HandoffItem]) -> list[dict[str, str]]:
    """Serializa ítems a lista de dicts ordenada.

    Args:
        items: Ítems.

    Returns:
        Lista de dicts JSON-ready.
    """
    return [
        {"item_id": item.item_id, "title": item.title, "status": item.status, "evidence": item.evidence}
        for item in items
    ]


def _compute_digest(
    run_id: str,
    objective: str,
    iteration: int,
    items: Sequence[HandoffItem],
    next_action: str,
) -> str:
    """sha256 canónico de los campos que definen el estado.

    Args:
        run_id: Run.
        objective: Objetivo.
        iteration: Iteración.
        items: Ítems.
        next_action: Siguiente acción.

    Returns:
        Hex digest de 64 caracteres.
    """
    payload = {
        "run_id": run_id,
        "objective": objective,
        "iteration": iteration,
        "items": _items_payload(items),
        "next_action": next_action,
    }
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def _make_state(
    run_id: str,
    objective: str,
    items: tuple[HandoffItem, ...],
    next_action: str,
    iteration: int,
    notes: str,
) -> HandoffState:
    """Construye y valida el estado con digest.

    Args:
        run_id: Run.
        objective: Objetivo.
        items: Ítems.
        next_action: Siguiente acción.
        iteration: Iteración.
        notes: Notas.

    Returns:
        Estado validado.

    Raises:
        ValueError: Si el estado no valida.
    """
    digest = _compute_digest(run_id, objective, iteration, items, next_action)
    state = HandoffState(SCHEMA_VERSION, run_id, objective, iteration, items, next_action, notes, digest)
    errors = validate_handoff(state)
    if errors:
        raise ValueError("WHAT: handoff invalido | WHY: " + "; ".join(errors) + " | WHERE: _make_state")
    return state


def build_handoff(
    run_id: str,
    objective: str,
    items: Sequence[HandoffItem],
    next_action: str,
    *,
    iteration: int = 0,
    notes: str = "",
) -> HandoffState:
    """Construye un estado de handoff con digest calculado.

    Args:
        run_id: Identificador del run (no vacío).
        objective: Objetivo (no vacío).
        items: Lista de ítems.
        next_action: Siguiente acción (no vacío).
        iteration: Iteración inicial (>=0).
        notes: Notas opcionales.

    Returns:
        ``HandoffState`` con ``context_digest``.

    Raises:
        ValueError: Si el estado resultante no valida.
    """
    return _make_state(run_id, objective, tuple(items), next_action, iteration, notes)


def _validate_items(items: Sequence[HandoffItem]) -> list[str]:
    """Valida ids únicos, estados y evidencia de ítems done.

    Args:
        items: Ítems.

    Returns:
        Errores encontrados.
    """
    errors: list[str] = []
    ids = [item.item_id for item in items]
    if len(ids) != len(set(ids)):
        errors.append("item_id duplicado")
    for item in items:
        if item.status not in STATUSES:
            errors.append(f"estado invalido en {item.item_id}: {item.status!r}")
        if item.status == "done" and not item.evidence.strip():
            errors.append(f"item done sin evidencia: {item.item_id}")
        if not item.item_id.strip() or not item.title.strip():
            errors.append("item sin item_id/title")
    return errors


def validate_handoff(state: HandoffState) -> list[str]:
    """Valida schema, identidad, ítems y digest.

    Args:
        state: Estado a validar.

    Returns:
        Lista de incidencias (vacía si es válido).
    """
    errors: list[str] = []
    if state.schema_version != SCHEMA_VERSION:
        errors.append("schema_version invalido")
    if not state.run_id.strip() or not state.objective.strip():
        errors.append("run_id/objective vacios")
    if state.iteration < 0:
        errors.append("iteration negativa")
    if not state.next_action.strip():
        errors.append("next_action vacio")
    errors.extend(_validate_items(state.items))
    expected = _compute_digest(state.run_id, state.objective, state.iteration, state.items, state.next_action)
    if state.context_digest != expected:
        errors.append("context_digest no coincide")
    return errors


def _replace_item(
    items: tuple[HandoffItem, ...], item_id: str, status: ItemStatus, evidence: str
) -> tuple[HandoffItem, ...]:
    """Devuelve los ítems con uno actualizado.

    Args:
        items: Ítems actuales.
        item_id: Id a actualizar.
        status: Nuevo estado.
        evidence: Evidencia nueva (vacía conserva la previa).

    Returns:
        Nueva tupla de ítems.

    Raises:
        ValueError: Si el ítem no existe.
    """
    index = next((i for i, item in enumerate(items) if item.item_id == item_id), None)
    if index is None:
        raise ValueError(f"item desconocido: {item_id!r}")
    old = items[index]
    updated = replace(old, status=status, evidence=evidence or old.evidence)
    return (*items[:index], updated, *items[index + 1 :])


def advance_handoff(
    state: HandoffState,
    item_id: str,
    status: ItemStatus,
    *,
    evidence: str = "",
    next_action: str | None = None,
) -> HandoffState:
    """Actualiza un ítem e incrementa la iteración con nuevo digest.

    Args:
        state: Estado actual.
        item_id: Ítem a actualizar.
        status: Nuevo estado.
        evidence: Evidencia (se conserva la previa si se omite).
        next_action: Siguiente acción (se conserva si None).
    Returns:
        Nuevo ``HandoffState`` validado.
    Raises:
        ValueError: Si el estado, ítem o estado destino son inválidos.
    """
    if status not in STATUSES:
        raise ValueError(f"status invalido: {status!r}")
    errors = validate_handoff(state)
    if errors:
        raise ValueError("WHAT: handoff invalido | WHY: " + "; ".join(errors))
    new_items = _replace_item(state.items, item_id, status, evidence)
    new_next = next_action if next_action is not None else state.next_action
    return _make_state(state.run_id, state.objective, new_items, new_next, state.iteration + 1, state.notes)


def handoff_to_dict(state: HandoffState) -> dict[str, object]:
    """Serializa el handoff a dict JSON-ready.

    Args:
        state: Estado.

    Returns:
        Dict con ítems como lista.
    """
    return {
        "schema_version": state.schema_version,
        "run_id": state.run_id,
        "objective": state.objective,
        "iteration": state.iteration,
        "items": _items_payload(state.items),
        "next_action": state.next_action,
        "notes": state.notes,
        "context_digest": state.context_digest,
    }


def write_handoff(state: HandoffState, path: Path) -> Path:
    """Escribe el handoff como JSON validado.

    Args:
        state: Estado a escribir.
        path: Destino.

    Returns:
        Ruta escrita.

    Raises:
        ValueError: Si el estado no valida.
    """
    errors = validate_handoff(state)
    if errors:
        raise ValueError("WHAT: handoff invalido | WHY: " + "; ".join(errors) + " | WHERE: write_handoff")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(handoff_to_dict(state), indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def _items_from_raw(raw_items: list[object]) -> tuple[HandoffItem, ...]:
    """Reconstruye ítems desde JSON.

    Args:
        raw_items: Lista cruda.

    Returns:
        Tupla de ``HandoffItem``.
    """
    return tuple(
        HandoffItem(
            item_id=str(item.get("item_id", "")),
            title=str(item.get("title", "")),
            status=str(item.get("status", "todo")),  # type: ignore[arg-type]
            evidence=str(item.get("evidence", "")),
        )
        for item in raw_items
        if isinstance(item, dict)
    )


def _state_from_mapping(data: Mapping[str, object]) -> HandoffState:
    """Reconstruye el estado desde un dict JSON.

    Args:
        data: Dict cargado.

    Returns:
        ``HandoffState`` sin validar.

    Raises:
        TypeError: Si items no es lista.
    """
    raw_items = data.get("items", [])
    if not isinstance(raw_items, list):
        raise TypeError("WHAT: handoff invalido | WHY: items debe ser lista | WHERE: load_handoff")
    return HandoffState(
        schema_version=int(data.get("schema_version", 0)),  # type: ignore[arg-type]
        run_id=str(data.get("run_id", "")),
        objective=str(data.get("objective", "")),
        iteration=int(data.get("iteration", 0)),  # type: ignore[arg-type]
        items=_items_from_raw(raw_items),
        next_action=str(data.get("next_action", "")),
        notes=str(data.get("notes", "")),
        context_digest=str(data.get("context_digest", "")),
    )


def load_handoff(path: Path) -> HandoffState:
    """Carga y valida un handoff JSON.

    Args:
        path: Archivo JSON.

    Returns:
        ``HandoffState`` reconstruido.

    Raises:
        ValueError: Si el JSON o el schema son inválidos.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"WHAT: handoff ilegible | WHY: {exc} | WHERE: load_handoff") from exc
    if not isinstance(data, Mapping):
        raise TypeError("WHAT: handoff invalido | WHY: raiz no es objeto | WHERE: load_handoff")
    state = _state_from_mapping(data)
    errors = validate_handoff(state)
    if errors:
        raise ValueError("WHAT: handoff invalido | WHY: " + "; ".join(errors) + " | WHERE: load_handoff")
    return state


def _counts_line(state: HandoffState) -> str:
    """Línea de conteos por estado.

    Args:
        state: Estado.

    Returns:
        Texto ``estado: done=...``.
    """
    statuses = ("done", "in_progress", "blocked", "todo")
    counts = {status: sum(1 for item in state.items if item.status == status) for status in statuses}
    return "estado: " + " ".join(f"{key}={value}" for key, value in counts.items())


def _append_notes(base: str, notes: str, max_chars: int) -> str:
    """Añade notas truncadas si hay espacio.

    Args:
        base: Texto base.
        notes: Notas.
        max_chars: Límite.

    Returns:
        Texto con notas o base.
    """
    if not notes.strip():
        return base
    room = max_chars - len(base) - len("\nnotas: ")
    if room <= 3:
        return base
    clipped = notes[: room - 3].rstrip()
    return base + "\nnotas: " + clipped + ("..." if len(notes) > room else "")


def compact_handoff(state: HandoffState, *, max_chars: int = 4000) -> str:
    """Resumen acotado para reinyectar en un contexto nuevo.

    Args:
        state: Estado.
        max_chars: Límite duro de caracteres (>=80).

    Returns:
        Texto de longitud ``<= max_chars``.

    Raises:
        ValueError: Si ``max_chars < 80``.
    """
    if max_chars < 80:
        raise ValueError("max_chars debe ser >= 80")
    blocked = [f"- {item.item_id}: {item.title}" for item in state.items if item.status == "blocked"]
    lines = [
        f"run={state.run_id} iter={state.iteration}",
        f"objetivo: {state.objective}",
        _counts_line(state),
        f"siguiente: {state.next_action}",
        *blocked,
    ]
    base = "\n".join(lines)
    if len(base) > max_chars:
        return base[: max_chars - 3] + "..."
    return _append_notes(base, state.notes, max_chars)


__all__ = [
    "SCHEMA_VERSION",
    "STATUSES",
    "HandoffItem",
    "HandoffState",
    "ItemStatus",
    "advance_handoff",
    "build_handoff",
    "compact_handoff",
    "handoff_to_dict",
    "load_handoff",
    "validate_handoff",
    "write_handoff",
]
