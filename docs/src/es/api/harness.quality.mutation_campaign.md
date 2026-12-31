<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.mutation_campaign`

Campaña de mutación con población cacheada y runner inyectable (SP-17).

## `CampaignOutcome`

Resultado inmutable de una corrida de poblacion.

### `run\_campaign(\*, root: Path, files: Sequence[str], packages: Sequence[str], cached\_records: Sequence[Mapping[str, object]], package\_for: Callable[[str], str], tests\_for: Callable[[str], tuple[str, ...]], run\_one: MutantExecutor, threshold\_for: Callable[[str], float], baseline\_check: BaselineChecker \| None = None, workers: int = 1) -> CampaignOutcome`

Ejecuta una campana con cache (ver ``CampaignOutcome``).

### `tests\_hash(root: Path, tests: Sequence[str]) -> str`

Calcula un hash estable del contenido de los tests seleccionados.

**Parámetros:**

- `root`: Raiz del repo.
- `tests`: Rutas de tests relativas a ``root``.

**Retorna:** SHA-256 hexadecimal del nombre y contenido de cada test (ordenado).
