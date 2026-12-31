<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.vram_guard`

vram\_guard.py — Guard de VRAM anti-OOM multi-vendor (NVIDIA/AMD/Metal).

### `footprint\_mb(model: str, default: int = 6600) -> int`

VRAM estimada del modelo (conservadora si desconocido).

**Parámetros:**

- `model`: Nombre/tag.
- `default`: Valor si no hay match (peor caso 9B Q4).

**Retorna:** MB estimados.

### `free\_vram\_mb() -> int \| None`

VRAM libre (MB) multi-vendor (None si no hay GPU/driver/comando).

**Retorna:** MB libres maximos o None (graceful).

### `fits\_in\_vram(need\_mb: int, free\_mb: int \| None, safety: float \| None = None) -> bool`

True si cabe con margen (None = sin dato: permitir con advertencia).

**Parámetros:**

- `need\_mb`: MB necesarios (> 0).
- `free\_mb`: MB libres (None = desconocido -> True + warning).
- `safety`: Margen 0..1; None usa ``GpuBudget.from\_env().vram\_safety``.

**Retorna:** True si need <= free\*safety (o free desconocido).

**Lanza:**

- `ValueError`: Si need <= 0, free negativo o safety fuera de (0,1].
