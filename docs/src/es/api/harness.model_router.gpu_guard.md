<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.gpu_guard`

gpu\_guard.py — capa de seguridad de VRAM anti-TDR (BSOD 0x116, 2026-10-01).

### `safe\_num\_ctx(model: str, free\_vram\_mb: int \| None, requested: int \| None = None, budget: GpuBudget \| None = None) -> int`

Ventana segura anti-TDR: nunca > techo y se reduce si falta VRAM.

**Parámetros:**

- `model`: Nombre/tag del modelo.
- `free\_vram\_mb`: MB libres (None = sin dato -> solo techo).
- `requested`: Ventana pedida; None usa la declarada del manifiesto.
- `budget`: Presupuesto GPU; None usa ``GpuBudget.from\_env()``.

**Retorna:** num\_ctx en [min\_safe\_ctx, safe\_ctx\_max].

### `should\_degrade(model: str, free\_vram\_mb: int \| None, budget: GpuBudget \| None = None) -> bool`

True si el modelo no cabe con el margen de seguridad (anti-OOM/TDR).

**Parámetros:**

- `model`: Nombre/tag del modelo.
- `free\_vram\_mb`: MB libres (None = sin dato).
- `budget`: Presupuesto GPU; None usa ``GpuBudget.from\_env()``.

**Retorna:** True si conviene cambiar a un modelo mas chico.

### `pick\_safe\_model(requested: str, candidates: Iterable[str], free\_vram\_mb: int \| None, budget: GpuBudget \| None = None) -> str`

Degrada al candidato mas chico que quepa (o deja `requested` si cabe).

**Parámetros:**

- `requested`: Modelo pedido por el router.
- `candidates`: Modelos alternativos (misma capacidad generativa).
- `free\_vram\_mb`: MB libres (None = sin dato -> no degrada).
- `budget`: Presupuesto GPU; None usa ``GpuBudget.from\_env()``.

**Retorna:** El modelo elegido (nunca lanza).
