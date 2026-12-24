<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.read_guard`

read\_guard.py — Shunt de lecturas grandes a artifacts (ADR-0088, Spotify).

## `GuardedRead`

Resultado de una lectura con shunt.

## `ReadGuard`

Guard de lecturas con spill a artifacts.

### `read(content: str) -> GuardedRead`

Lee con shunt: chico pasa, grande va a artifact.

### `retrieve(handle: str, offset: int = 0) -> str`

Recupera el contenido completo desde el handle.
