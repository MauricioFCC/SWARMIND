<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.runtime_detector`

RuntimeDetector — Deteccion automatica del runtime activo.

## `RuntimeInfo`

Informacion completa sobre un runtime detectado.

### `detect\_runtime(project\_root: Path \| None = None) -> RuntimeInfo`

Detecta automaticamente el runtime activo (env, directorio o API key).

### `get\_detected\_runtimes(project\_root: Path \| None = None) -> list[RuntimeInfo]`

Retorna todos los runtimes detectados en el proyecto.

**Parámetros:**

- `project\_root`: Raiz del proyecto.

**Retorna:** Lista de RuntimeInfo con detected=True para cada runtime presente.
