<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.compaction_calibration`

compaction\_calibration.py — Compaction calibrada (AgeMem) (ADR-0074).

### `estimate\_tokens(text: str) -> int`

Estima tokens de un texto con ratio chars/token ~4.

**Parámetros:**

- `text`: Texto a estimar (puede ser vacio).

**Retorna:** Tokens estimados (>= 0).

## `CompactionPolicy`

Politica de compaction calibrada.

### `compact\_calibrated(session\_text: str, policy: CompactionPolicy \| None = None) -> str`

Compacta la sesion segun la zona (ok/warn/critical) de la politica.

**Parámetros:**

- `session\_text`: Texto completo de la sesion (puede ser vacio).
- `policy`: Politica calibrada (None -> defaults AgeMem).

**Retorna:** Texto de sesion ajustado a la zona.
