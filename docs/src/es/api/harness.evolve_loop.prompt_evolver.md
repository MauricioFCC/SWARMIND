<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.prompt_evolver`

Prompt Evolver — GEPA-inspired prompt mutation and evaluation.

## `PromptEvolver`

Mutates, evaluates, and promotes agent profile prompts.

### `mutate\_prompt(agent\_profile\_path: str) -> list[str]`

Read the agent .md profile and create 3 mutated variants.

### `evaluate\_mutants(original: str, mutants: list[str], test\_task: str) -> dict[str, Any]`

Evaluate each mutant against a test task.

### `promote\_winner(winner\_path: str) -> bool`

Promote the winning mutant to replace the original profile.
