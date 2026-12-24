<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.swebench_mini`

swebench\_mini.py — Mini-SWE-bench interno (fixes reales + oraculo mutante).

## `FaultSpec`

Falla reversible como reemplazo de texto.

## `SWEInstance`

Instancia del benchmark.

## `OracleReport`

Veredicto de calidad del oraculo.

## `PatchVerdict`

Veredicto de un parche candidato.

### `run\_pytest(repo\_root: str \| Path, nodes: tuple[str, ...] \| list[str], timeout\_s: int = DEFAULT\_TIMEOUT\_S) -> subprocess.CompletedProcess[str]`

Ejecuta nodos pytest en subproceso y devuelve el CompletedProcess.

### `validate\_oracle(instance: SWEInstance, repo\_root: str \| Path, timeout\_s: int = DEFAULT\_TIMEOUT\_S) -> OracleReport`

Valida que los tests del caso cazarían la falla (modo mutante).

### `evaluate\_patch(instance: SWEInstance, patch\_text: str, repo\_root: str \| Path, timeout\_s: int = DEFAULT\_TIMEOUT\_S) -> PatchVerdict`

Evalua un parche candidato: FTP verdes + PTP intactos, con restore.
