<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.self_improver`

Self-improvement loop orchestrator.

## `SelfImprover`

Orchestrates iterative improvement cycles over skills.

### `run\_recursive\_round(skill\_name: str, base\_harness: Any, executor: Any, \*, proposer\_fn: Any = None, mode: str = 'parallel', k: int = 1, base\_dir: Any = None) -> Any`

Ejecuta una ronda de recursive harnessing (Harness2) y adopta el resultado.

### `run\_round(skill\_name: str, rounds: int = 1, input\_text: str \| None = None) -> list[ImprovementRound]`

Run N rounds of improvement for a given skill.

### `promote\_best\_snapshot(skill\_name: str) -> str \| None`

Promote the best-performing snapshot for a skill.

### `get\_status() -> list[SkillImprovementStatus]`

Return current improvement status for all tracked skills.

### `get\_round\_history(skill\_name: str) -> list[ImprovementRound]`

Get the full round history for a skill.

### `has\_been\_promoted(skill\_name: str) -> bool`

Check whether a skill's snapshot has been promoted.
