<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.federated_memory.convenience`

Federated Memory convenience — descubrimiento y sync entre proyectos.

### `discover\_federated\_projects(base\_dir: str \| None = None) -> list[str]`

Descubre proyectos federados escaneando directorios.

**Parámetros:**

- `base\_dir`: Directorio base (default: workspace root).

**Retorna:** Lista de nombres de proyectos federados.

### `sync\_all\_projects(base\_dir: str \| None = None) -> dict[str, int]`

Sincroniza todos los proyectos federados descubiertos.

**Retorna:** {project\_name: records\_imported}
