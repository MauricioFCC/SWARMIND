<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.vram_guard`

vram\_guard.py — Guard de VRAM anti-OOM multi-vendor (NVIDIA/AMD/Metal).

### `footprint\_mb(model: str, default: int = 6600) -> int`

VRAM estimada del modelo (conservadora si desconocido).

### `free\_vram\_mb() -> int \| None`

VRAM libre (MB) multi-vendor (None si no hay GPU/driver/comando).

### `fits\_in\_vram(need\_mb: int, free\_mb: int \| None, safety: float \| None = None) -> bool`

True si cabe con margen (None = sin dato: permitir con advertencia).
