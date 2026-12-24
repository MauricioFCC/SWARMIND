<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.ruscadb_loading`

Carga del C-ABI de RuscaDB, errores y deteccion de capacidades.

## `RuscadbError(RuntimeError)`

Error devuelto por el C-ABI de RuscaDB.

### `load\_library(path: str \| os.PathLike[str] \| None = None) -> ctypes.CDLL`

Carga la biblioteca del C-ABI y enlaza sus firmas.

### `last\_error() -> str`

Devuelve el ultimo mensaje de error del hilo actual.

### `capabilities() -> dict[str, bool]`

Devuelve que funciones extendidas expone la DLL cargada.
