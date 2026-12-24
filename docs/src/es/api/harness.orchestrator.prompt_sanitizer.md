<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.prompt_sanitizer`

prompt\_sanitizer.py — neutraliza inyeccion de prompts antes del routing/matching.

### `sanitize\_task(text: str) -> str`

Elimina lineas de inyeccion de prompt del texto de la tarea.

**Parámetros:**

- `text`: Texto crudo de la tarea.

**Retorna:** Texto saneado (puede ser "" si todo era inyeccion).

### `has\_injection(text: str) -> bool`

True si el texto contiene una linea/segmento de inyeccion detectable.

**Parámetros:**

- `text`: Texto crudo.

**Retorna:** True si `sanitize\_task` eliminaria al menos una linea.
