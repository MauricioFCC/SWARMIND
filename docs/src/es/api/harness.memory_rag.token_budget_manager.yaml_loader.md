<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.token_budget_manager.yaml_loader`

Carga de YAML de configuracion: funcion ``load\_yaml``.

### `load\_yaml(path: str \| Path) -> dict[str, Any]`

Carga un archivo YAML de configuracion como diccionario plano.

**Parámetros:**

- `path`: Ruta del archivo YAML.

**Retorna:** Contenido del YAML como dict.

**Lanza:**

- `FileNotFoundError`: Si el archivo no existe.
- `TypeError`: Si la raiz no es un mapping.
- `ValueError`: Si el YAML esta mal formado.
