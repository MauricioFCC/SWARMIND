<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.skill_audit_pipeline`

skill\_audit\_pipeline.py — Auditoria de skills en 6 fases (ADR-0089).

## `AuditPhase(enum.Enum)`

Las 6 fases en orden (enum inmutable).

## `SkillAuditReport`

Reporte de auditoria de una skill.

### `run\_skill\_audit(skill: str, phase\_fns: dict[AuditPhase, Callable[[str], list[str]]]) -> SkillAuditReport`

Ejecuta las 6 fases en orden sobre la skill.
