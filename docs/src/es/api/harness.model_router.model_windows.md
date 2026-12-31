<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.model_router.model_windows`

model\_windows.py — Presupuesto de ventana anti-volcado (ADR-0092).

### `recommend\_num\_ctx(model: str) -> int`

Recomienda num\_ctx para un modelo.

**Parámetros:**

- `model`: Nombre/tag del modelo.

**Retorna:** Ventana a solicitar, o DEFAULT\_NUM\_CTX si es desconocido.

### `fits\_in\_window(model: str, task\_chars: int, system\_tokens: int = SYSTEM\_BUDGET\_LEAN) -> bool`

True si sistema+tarea+respuesta acotada caben en la ventana MEDIDA.

**Parámetros:**

- `model`: Nombre/tag del modelo.
- `task\_chars`: Tamano de la tarea en chars.
- `system\_tokens`: Presupuesto de sistema en tokens.

**Retorna:** True si cabe con la reserva de respuesta intacta (anti-desborde KV).
