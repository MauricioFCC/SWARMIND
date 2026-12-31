<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.harness_critic`

Harness Critic — atribucion de fallos a causas harness-level + diffs locales.

## `HarnessCause`

Causa harness-level de un fallo (IMM: frozen dataclass).

## `HarnessDiff`

Diff local propuesto para una causa (IMM: frozen dataclass).

## `HarnessCritic`

Atribuye fallos a causas harness-level y propone diffs locales validados.

### `analyze(failure\_message: str, \*, component: str = '') -> HarnessCause`

Clasifica un fallo y construye su ``HarnessCause``.

**Parámetros:**

- `failure\_message`: Mensaje de error observado.
- `component`: Componente/archivo afectado (opcional, se anexa al change).

**Retorna:** La ``HarnessCause`` con categoria, evidencia, propuesta y confianza.

### `propose(failures: list[str], \*, component: str = '') -> list[HarnessDiff]`

Agrupa fallos por causa y propone UN diff local por causa.

**Parámetros:**

- `failures`: Lista de mensajes de fallo.
- `component`: Componente/archivo afectado (opcional).

**Retorna:** Un ``HarnessDiff`` no validado por cada causa distinta observada.

### `validate(diff: HarnessDiff, \*, before\_score: float, after\_score: float, held\_out\_delta: float = 0.0, regression\_tolerance: float = DEFAULT\_REGRESSION\_TOLERANCE) -> HarnessDiff`

Valida un diff con re-rollout (Pareto-aware + rollback safety).

**Parámetros:**

- `diff`: Diff a validar.
- `before\_score`: Score de la linea base (antes del cambio).
- `after\_score`: Score tras aplicar el cambio.
- `held\_out\_delta`: Delta de score en el conjunto held-out.
- `regression\_tolerance`: Regresion de held-out tolerada (>= 0).

**Retorna:** Una copia del diff con ``validated`` actualizado.

### `pareto\_accept(\*, accuracy\_before: float, accuracy\_after: float, wall\_clock\_before: float, wall\_clock\_after: float) -> tuple[bool, str]`

Decide sobre la frontera Pareto accuracy x wall-clock.

**Parámetros:**

- `accuracy\_before`: Accuracy de la linea base.
- `accuracy\_after`: Accuracy tras el cambio.
- `wall\_clock\_before`: Wall-clock de la linea base (segundos).
- `wall\_clock\_after`: Wall-clock tras el cambio (segundos).

**Retorna:** Tupla ``(aceptado, motivo)`` con explicacion determinista.
