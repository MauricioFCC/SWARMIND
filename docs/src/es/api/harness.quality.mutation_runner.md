<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.mutation_runner`

Ejecutor de mutantes sin ``fork`` (compatible con Windows nativo, SP-17).

### `module\_name\_for(rel\_file: str) -> str`

Convierte una ruta relativa ``.py`` en nombre de modulo importable.

### `run\_baseline(tests: Sequence[str], \*, root: Path, python\_exe: str \| None = None, timeout: float = DEFAULT\_TIMEOUT\_S) -> None`

Verifica que los tests pasan sobre el codigo original (baseline).

### `run\_mutant(mutant: GeneratedMutant, tests: Sequence[str], \*, root: Path, python\_exe: str \| None = None, timeout: float = DEFAULT\_TIMEOUT\_S) -> str`

Ejecuta los tests contra un mutante (``killed`` \| ``survived``).
