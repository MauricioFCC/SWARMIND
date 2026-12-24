<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.quality.shell_compress`

Compresor determinista de salida shell para ahorrar tokens (ciclo 11.125).

## `CompressedOutput`

Resultado de comprimir una salida de comando.

### `compress\_output(text: str, \*, max\_lines: int = DEFAULT\_MAX\_LINES, max\_chars: int = DEFAULT\_MAX\_CHARS, max\_line\_chars: int = DEFAULT\_MAX\_LINE\_CHARS) -> CompressedOutput`

Comprime salida shell respetando presupuesto (nunca peor).
