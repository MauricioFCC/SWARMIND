<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.memory_bootstrap`

Bootstrap y migración de la memoria colectiva (ciclo 11.20 — spec memory-lifecycle).

## `BootstrapReport`

Resultado de ``bootstrap\_memory``.

## `LocalFork`

Memoria local detectada en un proyecto.

## `MigrationReport`

Resultado de ``migrate\_local\_to\_central``.

### `default\_memory\_root() -> Path`

Raiz de la memoria colectiva (cross-platform).

### `bootstrap\_memory(root: Path \| None = None) -> BootstrapReport`

Crea la memoria colectiva si no existe (primera instalacion).

### `detect\_project\_local\_memory(project\_root: Path) -> LocalFork \| None`

Detecta fork de memoria local del proyecto (cualquier SO).

### `migrate\_local\_to\_central(local\_db: Path, central\_db: Path, \*, force\_newer: bool \| None = None) -> MigrationReport`

Fusiona la memoria local del proyecto hacia el central.

### `prune\_volatile\_collections(central\_db: Path, max\_bytes: int = VOLATILE\_MAX\_BYTES) -> list[str]`

Elimina colecciones volátiles que exceden el tope de tamaño.
