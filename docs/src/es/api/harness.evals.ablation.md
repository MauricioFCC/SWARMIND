<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evals.ablation`

ablation.py — ablación de componentes y perfil swarmind-lite (SP-05).

## `HarnessProfile`

Perfil de componentes activos.

### `enabled() -> tuple[str, ...]`

Lista de componentes activos.

**Retorna:** Tupla de nombres de componentes en True.

## `AblationResult`

Resultado de un perfil en la matriz de ablación.

## `AblationReport`

Reporte de la matriz de ablación.

### `ranking() -> tuple[AblationResult, ...]`

Ordena perfiles por pass rate descendente (desempate por nombre).

**Retorna:** Tupla ordenada de resultados.

### `drop\_component(profile: HarnessProfile, component: str) -> HarnessProfile`

Devuelve una copia del perfil con un componente apagado.

**Parámetros:**

- `profile`: Perfil base.
- `component`: Componente a apagar.

**Retorna:** Nuevo perfil con ``ablated=component``.

**Lanza:**

- `ValueError`: Si el componente no existe.

### `ablation\_matrix(base: HarnessProfile = FULL\_PROFILE) -> tuple[HarnessProfile, ...]`

Construye un perfil por cada componente apagado.

**Parámetros:**

- `base`: Perfil de partida.

**Retorna:** Tupla de perfiles (uno por componente en ``COMPONENTS``).

### `run\_ablation(profiles: Sequence[HarnessProfile], task\_ids: Sequence[str], executor: AblationExecutor, \*, trials: int = 1) -> AblationReport`

Mide cada perfil frente al perfil base (el primero de ``profiles``).

**Parámetros:**

- `profiles`: Perfiles; el primero es la línea base.
- `task\_ids`: Tareas no vacías.
- `executor`: Callable ``(task\_id, perfil, trial) -> bool``.
- `trials`: Repeticiones por tarea (>=1).

**Retorna:** ``AblationReport`` con delta en pp frente a la base.

**Lanza:**

- `ValueError`: Si las entradas son inválidas.

### `marginal\_loss\_pp(report: AblationReport, component: str) -> float`

Cuánto cae el pass rate al apagar un componente (en pp).

**Parámetros:**

- `report`: Reporte de ablación.
- `component`: Componente apagado.

**Retorna:** Pérdida en pp (``-delta\_pp`` del perfil que lo apaga).

**Lanza:**

- `KeyError`: Si el reporte no contiene ese componente.
