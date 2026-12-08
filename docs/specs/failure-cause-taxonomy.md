# Spec — Taxonomía de causa en el Failure Registry (system design)

> Estado: **implementada** (2026-12-08, ciclo system-design).
> Dueño: `harness/failure_registry/registry.py`.
> Research: `docs/research/frontier-2026-12-08-system-design.md`.

## 1. Objetivo

Separar el **síntoma** (`FailureType`) de la **causa de sistema** en cada fallo
registrado, para que el triage y la destilación de skills distingan hardware,
software, personas y código generado por IA.

## 2. Problema

`FailureRecord` clasifica por tipo (runtime/test/lint/security/…) pero no por
causa. La lección 3 del material de system design distingue tres (o cuatro)
razones por las que un sistema rompe, y añade una específica de 2026: código de
IA que «parece correcto» pero no lo es. Sin ese eje, el registro no puede
responder «¿cuántos fallos vienen de una premisa de IA vs de una config?».

## 3. Diseño

```python
class CauseClass(str, Enum):
    HARDWARE = "hardware"
    SOFTWARE = "software"
    PEOPLE = "people"
    AI_CODE = "ai-code"

@dataclass(frozen=True)
class FailureRecord:
    ...
    severity: Severity
    cause_class: CauseClass = CauseClass.SOFTWARE   # retrocompatible
```

- `__post_init__` normaliza (`str`/`CauseClass`/`None`→`software`) y falla con
  WHAT/WHY/WHERE ante valores desconocidos.
- `to_dict`/`from_dict` incluyen el campo; los JSONL viejos sin él se cargan
  como `software`.
- `FailureRegistry.record(..., cause_class=...)` acepta enum o string.

Coste: O(1) por escritura, +1 campo por registro; sin migración.

## 4. Criterios de aceptación

- **AC-FC1** — El valor por defecto es `SOFTWARE`; un dict sin `cause_class`
  se deserializa como `SOFTWARE`.
- **AC-FC2** — `record(cause_class="ai-code")` persiste `"ai-code"` en el JSONL
  y se relee como `CauseClass.AI_CODE`.
- **AC-FC3** — Un valor desconocido lanza `ValueError` con `WHAT:`, `WHY:` y
  `WHERE:` tanto en `record()` como en `from_dict()`.
- **AC-FC4** — `to_dict()` emite el valor string (no el enum).
- **AC-FC5** — Mutantes: cambiar el default rompe AC-FC1; ignorar el campo en
  `from_dict` rompe AC-FC2.

## 5. Propiedades

- **P1** — Roundtrip: `from_dict(to_dict(r)).cause_class == r.cause_class`.
- **P2** — Idempotencia de normalización: `_parse_cause(_parse_cause(x))` es
  estable.

## 6. No aplicado

- **Canary de prompts/skills** (lección 4): requiere infraestructura de
  evaluación por cohortes; se aplaza.
- **Advisor de índice faltante** (lección 8): heurística sobre latencia sin
  caso medido todavía.
- **Motor LSM/B-tree propio** (lección 9): RuscaDB ya lo implementa.
