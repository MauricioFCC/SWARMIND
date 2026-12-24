<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.mutation_runner`

Ejecutor de mutantes sin ``fork`` (compatible con Windows nativo, SP-17).

### `module\_name\_for(rel\_file: str) -> str`

Convierte una ruta relativa ``.py`` en nombre de modulo importable.

**Parámetros:**

- `rel\_file`: Ruta relativa POSIX (p. ej. ``harness/kernel/mailbox.py``).

**Retorna:** Nombre dotted (``harness.kernel.mailbox``).

### `run\_baseline(tests: Sequence[str], \*, root: Path, python\_exe: str \| None = None, timeout: float = DEFAULT\_TIMEOUT\_S) -> None`

Verifica que los tests pasan sobre el codigo original (baseline).

### `run\_mutant(mutant: GeneratedMutant, tests: Sequence[str], \*, root: Path, python\_exe: str \| None = None, timeout: float = DEFAULT\_TIMEOUT\_S) -> str`

Ejecuta los tests contra un mutante (``killed`` \| ``survived``).

**Parámetros:**

- `mutant`: Mutante con su fuente completa.
- `tests`: Tests relativos a ``root``.
- `root`: Raiz del repo.
- `python\_exe`: Interprete (default ``sys.executable``).
- `timeout`: Timeout del subproceso en segundos.

**Retorna:** ``"killed"`` si los tests fallan o expiran; ``"survived"`` si pasan.
