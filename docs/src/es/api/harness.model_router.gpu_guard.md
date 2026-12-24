<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.gpu_guard`

gpu\_guard.py — capa de seguridad de VRAM anti-TDR (BSOD 0x116, 2026-10-01).

### `safe\_num\_ctx(model: str, free\_vram\_mb: int \| None, requested: int \| None = None, budget: GpuBudget \| None = None) -> int`

Ventana segura anti-TDR: nunca > techo y se reduce si falta VRAM.

### `should\_degrade(model: str, free\_vram\_mb: int \| None, budget: GpuBudget \| None = None) -> bool`

True si el modelo no cabe con el margen de seguridad (anti-OOM/TDR).

### `pick\_safe\_model(requested: str, candidates: Iterable[str], free\_vram\_mb: int \| None, budget: GpuBudget \| None = None) -> str`

Degrada al candidato mas chico que quepa (o deja `requested` si cabe).
