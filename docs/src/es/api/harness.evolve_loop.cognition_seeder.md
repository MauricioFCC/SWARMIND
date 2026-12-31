<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.cognition_seeder`

Cognition Seeder — siembra el cognition store desde documentos versionados.

## `SeedSource`

Documento fuente del que se extraen lecciones.

## `CognitionSeeder`

Siembra el cognition store desde documentos versionados (idempotente).

### `seed\_from\_roadmap(path: Path) -> list[CognitionLesson]`

Siembra lecciones de arquitectura desde un ``estado.md``.

**Parámetros:**

- `path`: Ruta al markdown del roadmap.

**Retorna:** Lista de lecciones NUEVAS creadas (vacia si el archivo falta o no

**Retorna:** hay ADRs parseables).

### `seed\_from\_mejoras(path: Path) -> list[CognitionLesson]`

Siembra lecciones de mejora desde ``.MEJORAS\_SWARMIND.md``.

**Parámetros:**

- `path`: Ruta al markdown de mejoras.

**Retorna:** Lista de lecciones NUEVAS creadas (vacia si el archivo falta o no

**Retorna:** hay secciones).

### `seed\_all(sources: tuple[SeedSource, ...] \| None = None) -> list[CognitionLesson]`

Siembra desde las fuentes por defecto del repo (o las inyectadas).

**Parámetros:**

- `sources`: Fuentes a sembrar. Si es ``None`` usa ``DEFAULT\_SOURCES``
(roadmap + mejoras del repo).

**Retorna:** Lista de lecciones NUEVAS creadas en todas las fuentes.
