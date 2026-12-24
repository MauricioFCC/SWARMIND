<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.orchestrator.multi_harness.converter_base`

HarnessConverter — Clase base abstracta para adaptadores de runtime.

## `ExportResult`

Resultado de una operacion de exportacion.

## `HarnessConverter(ABC)`

Clase base abstracta para convertidores de runtime.

### `export\_agents(dry\_run: bool = False) -> ExportResult`

Exporta los agentes Swarmind al formato nativo del runtime.

**Parámetros:**

- `dry\_run`: Si es True, solo simula la operacion sin escribir.

**Retorna:** ExportResult con el resultado de la exportacion.

### `export\_skills(dry\_run: bool = False) -> ExportResult`

Exporta los skills Swarmind al formato nativo del runtime.

**Parámetros:**

- `dry\_run`: Si es True, solo simula la operacion sin escribir.

**Retorna:** ExportResult con el resultado de la exportacion.

### `export\_config(dry\_run: bool = False) -> ExportResult`

Exporta la configuracion general de Swarmind al runtime.

**Parámetros:**

- `dry\_run`: Si es True, solo simula la operacion sin escribir.

**Retorna:** ExportResult con el resultado de la exportacion.

### `export\_all(dry\_run: bool = False) -> dict[str, ExportResult]`

Exporta agentes + skills + config al runtime destino.

**Parámetros:**

- `dry\_run`: Si es True, solo simula sin escribir archivos.

**Retorna:** Diccionario con {'agents': ExportResult, 'skills': ExportResult,

**Retorna:** 'config': ExportResult}.

### `validate() -> list[str]`

Valida que el proyecto Swarmind tenga los archivos minimos necesarios.

**Retorna:** Lista de errores de validacion. Lista vacia si todo esta correcto.
