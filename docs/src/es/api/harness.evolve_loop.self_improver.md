<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.self_improver`

Self-improvement loop orchestrator.

## `SelfImprover`

Orchestrates iterative improvement cycles over skills.

### `run\_recursive\_round(skill\_name: str, base\_harness: Any, executor: Any, \*, proposer\_fn: Any = None, mode: str = 'parallel', k: int = 1, base\_dir: Any = None) -> Any`

Ejecuta una ronda de recursive harnessing (Harness2) y adopta el resultado.

### `run\_round(skill\_name: str, rounds: int = 1, input\_text: str \| None = None) -> list[ImprovementRound]`

Run N rounds of improvement for a given skill.

**Parámetros:**

- `skill\_name`: The name of the skill to improve.
- `rounds`: Number of improvement rounds to run (default 1).
- `input\_text`: Optional base response to evaluate.  If omitted,
a templated placeholder is used.

**Retorna:** List of ``ImprovementRound`` records, one per round.

### `promote\_best\_snapshot(skill\_name: str) -> str \| None`

Promote the best-performing snapshot for a skill.

**Parámetros:**

- `skill\_name`: The skill whose best snapshot should be promoted.

**Retorna:** The snapshot ID, or ``None`` if no snapshot exists.

### `get\_status() -> list[SkillImprovementStatus]`

Return current improvement status for all tracked skills.

**Retorna:** List of ``SkillImprovementStatus`` dataclass instances.

### `get\_round\_history(skill\_name: str) -> list[ImprovementRound]`

Get the full round history for a skill.

**Parámetros:**

- `skill\_name`: The skill name.

**Retorna:** List of ``ImprovementRound`` records, or empty list.

### `has\_been\_promoted(skill\_name: str) -> bool`

Check whether a skill's snapshot has been promoted.
