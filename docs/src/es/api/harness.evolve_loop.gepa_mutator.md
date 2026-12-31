<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.gepa_mutator`

GEPA (Genetic Evolutionary Prompt Algorithm) — prompt mutator inspirado en algoritmos evolutivos.

## `MutantPrompt`

MutantPrompt.

## `GEPAMutator`

Genetic Evolutionary Prompt Algorithm mutator.

### `create\_mutants(source\_agent: str, original\_prompt: str, num\_mutants: int = 3, strategies: list[str] \| None = None) -> list[MutantPrompt]`

Generate N mutated variants of a prompt.

**Parámetros:**

- `source\_agent`: Agent name (e.g. "software-engineer").
- `original\_prompt`: The full system prompt text.
- `num\_mutants`: How many variants to generate.
- `strategies`: Subset of strategies to use (default: all).

**Retorna:** List of MutantPrompt, one per variant.

### `score\_and\_promote(mutants: list[MutantPrompt], test\_scores: dict[str, float]) -> tuple[MutantPrompt, float]`

Score mutants and return the winner.

**Parámetros:**

- `mutants`: List of MutantPrompt to evaluate.
- `test\_scores`: Dict mapping mutant\_id -> float score.

**Retorna:** (winning mutant, winning score) tuple.

### `get\_mutation\_log() -> list[dict[str, Any]]`

Get mutation log.
