<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.mutation_population`

Poblacion long-standing de mutantes: cache, invalidacion y score (SP-17).

## `RefreshPlan`

Resultado de planificar un refresco de poblacion.

### `load\_population(path: Path) -> list[dict[str, object]]`

Carga los registros de una poblacion JSON versionada.

**Parámetros:**

- `path`: Ruta del archivo de poblacion.

**Retorna:** Lista de registros; vacia si el archivo no existe.

**Lanza:**

- `ValueError`: Si el JSON es invalido, falta ``schema\_version``/``mutants``
o la version no coincide.
- `TypeError`: Si el payload no es un objeto o ``mutants`` no es lista.

### `write\_population(path: Path, records: Sequence[Mapping[str, object]]) -> None`

Persiste la poblacion ordenada y con ``schema\_version``.

**Parámetros:**

- `path`: Ruta destino (crea directorios padre).
- `records`: Registros de mutantes a guardar.

### `plan\_refresh(cached\_records: Sequence[Mapping[str, object]], generated: Sequence[GeneratedMutant], \*, selected\_files: set[str], tests\_hash\_by\_file: Mapping[str, str]) -> RefreshPlan`

Decide que mutantes se reutilizan, marcan ``stale`` o se ejecutan.

### `finalize\_records(plan: RefreshPlan, results: Mapping[str, str], tests\_hash\_by\_file: Mapping[str, str]) -> list[dict[str, object]]`

Combina el plan con los resultados de ejecucion en registros finales.

**Parámetros:**

- `plan`: Plan de refresco.
- `results`: Mapa ``mutant.id -> killed\|survived``.
- `tests\_hash\_by\_file`: Hash de tests por archivo fuente.

**Retorna:** Lista ordenada de registros persistibles.

**Lanza:**

- `ValueError`: Si falta el resultado de un mutante pendiente o el estado
no es ``killed``/``survived``.

### `build\_report(records: Sequence[Mapping[str, object]], packages: Sequence[str], threshold\_for: Callable[[str], float], \*, reused: int = 0, new: int = 0) -> dict[str, object]`

Construye el reporte JSON con score por paquete y fallos de umbral.
