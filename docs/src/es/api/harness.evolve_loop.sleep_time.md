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

**Parámetros:**

- `entries`: Recuerdos de entrada.
- `threshold`: Umbral de similitud.

**Retorna:** ``(unicos, merged)`` con recuerdos fusionados.

### `consolidate(entries: Sequence[MemoryEntry], policy: SleepPolicy = DEFAULT\_POLICY) -> SleepReport`

Ejecuta el ciclo de consolidación offline.

**Parámetros:**

- `entries`: Recuerdos candidatos.
- `policy`: Política de consolidación.

**Retorna:** ``SleepReport`` con conservados, descartados y ahorro.

**Lanza:**

- `ValueError`: Si hay ``entry\_id`` duplicados.

### `playbook\_block(report: SleepReport, \*, max\_chars: int = 2000) -> str`

Renderiza los recuerdos conservados como bloque compacto.

**Parámetros:**

- `report`: Reporte de consolidación.
- `max\_chars`: Límite duro de caracteres (>=20).

**Retorna:** Texto de longitud ``<= max\_chars``.

**Lanza:**

- `ValueError`: Si ``max\_chars < 20``.
