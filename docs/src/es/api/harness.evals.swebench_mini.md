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

**Parámetros:**

- `repo\_root`: Directorio donde corre pytest.
- `nodes`: Nodos `path::test` a ejecutar.
- `timeout\_s`: Timeout de la corrida.

**Retorna:** `CompletedProcess` con stdout/stderr capturados; `returncode` decide.

**Lanza:**

- `subprocess.TimeoutExpired`: Si la corrida excede `timeout\_s`.
- `OSError`: Si el interprete no puede lanzarse.

### `validate\_oracle(instance: SWEInstance, repo\_root: str \| Path, timeout\_s: int = DEFAULT\_TIMEOUT\_S) -> OracleReport`

Valida que los tests del caso cazarían la falla (modo mutante).

**Parámetros:**

- `instance`: Instancia con falla inyectable.
- `repo\_root`: Raiz del arbol a evaluar.
- `timeout\_s`: Timeout por corrida pytest.

**Retorna:** ORACLE\_OK, ORACLE\_WEAK o ERROR.

### `evaluate\_patch(instance: SWEInstance, patch\_text: str, repo\_root: str \| Path, timeout\_s: int = DEFAULT\_TIMEOUT\_S) -> PatchVerdict`

Evalua un parche candidato: FTP verdes + PTP intactos, con restore.

**Parámetros:**

- `instance`: Instancia a evaluar.
- `patch\_text`: Diff unificado aplicable con `git apply`.
- `repo\_root`: Repo git donde aplicar.
- `timeout\_s`: Timeout de la corrida pytest.

**Retorna:** RESOLVED, UNRESOLVED o ERROR.
