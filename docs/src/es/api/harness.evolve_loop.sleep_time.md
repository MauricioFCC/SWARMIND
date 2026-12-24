<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.evolve_loop.sleep_time`

sleep\_time.py — consolidación offline de memoria estilo ACE (SP-11).

## `MemoryEntry`

Recuerdo candidato a consolidación.

## `SleepPolicy`

Política de consolidación.

## `SleepReport`

Resultado de la consolidación.

### `dedupe\_entries(entries: Sequence[MemoryEntry], threshold: float) -> tuple[list[MemoryEntry], int]`

Fusiona recuerdos con Jaccard >= umbral.

### `consolidate(entries: Sequence[MemoryEntry], policy: SleepPolicy = DEFAULT\_POLICY) -> SleepReport`

Ejecuta el ciclo de consolidación offline.

### `playbook\_block(report: SleepReport, \*, max\_chars: int = 2000) -> str`

Renderiza los recuerdos conservados como bloque compacto.
