<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.prompt_sanitizer`

prompt\_sanitizer.py — neutraliza inyeccion de prompts antes del routing/matching.

### `sanitize\_task(text: str) -> str`

Elimina lineas de inyeccion de prompt del texto de la tarea.

### `has\_injection(text: str) -> bool`

True si el texto contiene una linea/segmento de inyeccion detectable.
