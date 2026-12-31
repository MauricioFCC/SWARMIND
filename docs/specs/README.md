# Specs (SDD)

Registro cronológico de especificaciones de SWARMIND. Cada archivo documenta
un contrato funcional de su fecha; el estado vigente del sistema se consulta
en [`docs/src/es/roadmap/estado.md`](../src/es/roadmap/estado.md) y el detalle
de cambios en [`CHANGELOG.md`](../../CHANGELOG.md). Las specs históricas no se
reescriben retroactivamente: si un contrato cambia se crea/actualiza una spec
nueva o se deja nota de su estado.

## Specs de referencia reciente

- [`cierre-pendientes-memoria.md`](cierre-pendientes-memoria.md) — cierre de pendientes de memoria: maintenance default, bi-temporalidad, retiro y skips.
- [`memoria-provenance-temporal.md`](memoria-provenance-temporal.md) — `retrieved_at`, historial de revisiones y `history` del catálogo.
- [`auditoria-memoria-central.md`](auditoria-memoria-central.md) — auditoría y mantenimiento de la memoria central (catálogo, backup, doctor).
- [`limits-cleanup-formulas-skips.md`](limits-cleanup-formulas-skips.md) — limpieza viable de límites de fórmulas, benchmark y skips.
- [`principles-metrics-o-formulas.md`](principles-metrics-o-formulas.md) — O(·) como métrica universal y catálogo de fórmulas aplicables.
- [`frontier-command-adaptativo.md`](frontier-command-adaptativo.md) — `/frontera` adaptativo por stack, lenguaje y situación.
- [`docs-api-recursiva.md`](docs-api-recursiva.md) — API recursiva, `--check`, `--dry-run` y barrido CRUD.
- [`docs-site-enlaces-externos.md`](docs-site-enlaces-externos.md) — sitio mdBook, enlaces externos y archivado de históricos.
- [`docs-ssot-drift.md`](docs-ssot-drift.md) — consistencia de docs contra `.opencode/`.
- [`repo-image-docs-2026-11-06.md`](repo-image-docs-2026-11-06.md) — fachada README/hubs/índices.
- [`frontier-cycle.md`](frontier-cycle.md) — procedimiento del ciclo frontera.
- [`tdd-mutation-gate.md`](tdd-mutation-gate.md) — umbrales de mutación por paquete.

## Convenciones

- Una spec debe tener objetivo, ACs testeables, diseño, límites honestos y
  enlaces a tests/evidencia.
- Las specs viven versionadas; los ADR de gobierno son locales y no se
  enlazan desde documentación pública.
- `python scripts/check_docs_links.py` valida también los enlaces internos de
  `docs/specs/` y `docs/research/`.
