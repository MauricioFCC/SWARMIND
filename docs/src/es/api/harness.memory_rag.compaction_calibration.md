<!-- GENERADO POR scripts/gen_docs_api.py — NO editar a mano. Regenerar con `python scripts/gen_docs_api.py`. -->

# API — `harness.memory_rag.compaction_calibration`

compaction\_calibration.py — Compaction calibrada (AgeMem) (ADR-0074).

### `estimate\_tokens(text: str) -> int`

Estima tokens de un texto con ratio chars/token ~4.

## `CompactionPolicy`

Politica de compaction calibrada.

### `compact\_calibrated(session\_text: str, policy: CompactionPolicy \| None = None) -> str`

Compacta la sesion segun la zona (ok/warn/critical) de la politica.
