<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.pbt_templates`

pbt\_templates.py — Property-Based Testing con Templates verificables.

## `PBTTemplate`

Template de property-based testing con holes rellenables.

### `fill(\*\*kwargs) -> str`

Rellena los holes del template con kwargs.

**Parámetros:**

- `\*\*kwargs`: Valores para cada hole {nombre\_hole}.

**Retorna:** Codigo del test con holes reemplazados.

### `required\_holes() -> list[str]`

Extrae los nombres de holes requeridos del template.

### `get\_template(name: str) -> PBTTemplate \| None`

Obtiene un template por nombre.

### `suggest\_templates(description: str) -> list[PBTTemplate]`

Sugiere templates relevantes basado en palabras clave de la descripcion.

**Parámetros:**

- `description`: Descripcion de la funcion a testear.

**Retorna:** Lista de templates relevantes ordenados por pertinencia.

### `templates\_by\_tag(tag: str) -> list[PBTTemplate]`

Filtra templates por tag.
