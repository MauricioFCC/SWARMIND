<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.tutor.store`

Persistencia JSON atómica del estado del modo tutor.

### `default\_state\_path() -> Path`

Ruta del estado del tutor (env > MEMORY\_ROOT > Documents portable).

**Retorna:** ``TUTOR\_STATE\_PATH`` si está definido; si no,

**Retorna:** ``<MEMORY\_ROOT>/data/tutor/sessions.json``; si no,

**Retorna:** ``Path.home()/Documents/Memory\_Proyects/data/tutor/sessions.json``.

## `TutorStore`

Almacén JSON de sesiones de tutoría (escritura atómica).

### `save(session: TutorSession) -> Path`

Guarda (o reemplaza) la sesión por tema; devuelve la ruta.

### `load(topic: str) -> TutorSession \| None`

Carga una sesión por tema (``None`` si no existe).

### `list() -> list[TutorSession]`

Lista todas las sesiones guardadas.

### `active() -> TutorSession \| None`

Sesión más reciente por ``started\_at`` (``None`` si no hay).

### `clear(topic: str) -> bool`

Elimina una sesión; True si existía.
