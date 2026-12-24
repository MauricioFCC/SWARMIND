<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.ablation`

ablation.py — ablación de componentes y perfil swarmind-lite (SP-05).

## `HarnessProfile`

Perfil de componentes activos.

### `enabled() -> tuple[str, ...]`

Lista de componentes activos.

## `AblationResult`

Resultado de un perfil en la matriz de ablación.

## `AblationReport`

Reporte de la matriz de ablación.

### `ranking() -> tuple[AblationResult, ...]`

Ordena perfiles por pass rate descendente (desempate por nombre).

### `drop\_component(profile: HarnessProfile, component: str) -> HarnessProfile`

Devuelve una copia del perfil con un componente apagado.

### `ablation\_matrix(base: HarnessProfile = FULL\_PROFILE) -> tuple[HarnessProfile, ...]`

Construye un perfil por cada componente apagado.

### `run\_ablation(profiles: Sequence[HarnessProfile], task\_ids: Sequence[str], executor: AblationExecutor, \*, trials: int = 1) -> AblationReport`

Mide cada perfil frente al perfil base (el primero de ``profiles``).

### `marginal\_loss\_pp(report: AblationReport, component: str) -> float`

Cuánto cae el pass rate al apagar un componente (en pp).
