<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.cognition_seeder`

Cognition Seeder — siembra el cognition store desde documentos versionados.

## `SeedSource`

Documento fuente del que se extraen lecciones.

## `CognitionSeeder`

Siembra el cognition store desde documentos versionados (idempotente).

### `seed\_from\_roadmap(path: Path) -> list[CognitionLesson]`

Siembra lecciones de arquitectura desde un ``estado.md``.

### `seed\_from\_mejoras(path: Path) -> list[CognitionLesson]`

Siembra lecciones de mejora desde ``.MEJORAS\_SWARMIND.md``.

### `seed\_all(sources: tuple[SeedSource, ...] \| None = None) -> list[CognitionLesson]`

Siembra desde las fuentes por defecto del repo (o las inyectadas).
