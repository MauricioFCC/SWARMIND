<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.prompt_evolver`

Prompt Evolver — GEPA-inspired prompt mutation and evaluation.

## `PromptEvolver`

Mutates, evaluates, and promotes agent profile prompts.

### `mutate\_prompt(agent\_profile\_path: str) -> list[str]`

Read the agent .md profile and create 3 mutated variants.

**Parámetros:**

- `agent\_profile\_path`: Absolute path to the agent .md profile.

**Retorna:** List of 3 file paths to the generated mutant files.

### `evaluate\_mutants(original: str, mutants: list[str], test\_task: str) -> dict[str, Any]`

Evaluate each mutant against a test task.

**Parámetros:**

- `original`: Path to the original profile.
- `mutants`: List of paths to mutant profiles.
- `test\_task`: A task description to test against.

**Retorna:** Dict mapping variant label -> {tokens, success, time, score}.

### `promote\_winner(winner\_path: str) -> bool`

Promote the winning mutant to replace the original profile.

**Parámetros:**

- `winner\_path`: Path to the winning mutant .md file.

**Retorna:** ``True`` if promotion succeeded.
