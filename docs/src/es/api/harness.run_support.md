<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.run_support`

Helpers de harness/run.py extraidos para cumplir la regla AGR.

### `print\_update\_notice\_if\_due(node=None) -> bool`

Aviso de update en runtime (spec self-update-notice.md SU-01..SU-05).

**Parámetros:**

- `node`: Override de raíz para tests (no perturba runs productivos).

**Retorna:** True si se imprimió el aviso, False en caso contrario.
