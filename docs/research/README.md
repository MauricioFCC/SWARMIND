# Research (paper trail)

Registro cronológico de investigación frontera de SWARMIND. Cada documento
`frontier-YYYY-MM-DD-<tema>.md` conserva hipótesis, fuentes verificadas,
mediciones y decisiones de su fecha; **no se reescribe** para reflejar cambios
posteriores. El estado vigente y los pendientes viven en
[`docs/src/es/roadmap/estado.md`](../src/es/roadmap/estado.md).

## Documentos recientes

- [`frontier-2026-12-30-cierre-pendientes-memoria.md`](frontier-2026-12-30-cierre-pendientes-memoria.md) — cierre de pendientes: maintenance default, bi-temporalidad, retiro legacy, mutación y skips.
- [`frontier-2026-12-30-memorias-harness-provenance-temporal.md`](frontier-2026-12-30-memorias-harness-provenance-temporal.md) — memorias de harness (Zep/Mem0/LongMemEval) y provenance temporal del catálogo.
- [`frontier-2026-12-30-auditoria-memoria-central.md`](frontier-2026-12-30-auditoria-memoria-central.md) — auditoría de la memoria central, catálogo y configuración.
- [`frontier-2026-12-30-limites-cleanup-formulas-skips.md`](frontier-2026-12-30-limites-cleanup-formulas-skips.md) — viabilidad de adaptar límites de fórmulas, benchmark y skips.
- [`frontier-2026-12-28-principles-metrics-formulas.md`](frontier-2026-12-28-principles-metrics-formulas.md) — O(·) como métrica universal y fórmulas aplicables.
- [`frontier-2026-12-28-frontera-adaptativa.md`](frontier-2026-12-28-frontera-adaptativa.md) — `/frontera` adaptativo por stack, lenguaje y situación.
- [`frontier-2026-12-23-auditoria-docs-api.md`](frontier-2026-12-23-auditoria-docs-api.md) — API recursiva, CRUD documental y enlaces.
- [`frontier-2026-12-23-docs-navegacion.md`](frontier-2026-12-23-docs-navegacion.md) — navegación README/hubs y patrones de repos similares.
- [`frontier-2026-12-23-tools-tokens.md`](frontier-2026-12-23-tools-tokens.md) — compresión shell, RepoMap, MCP y testmon.
- [`frontier-2026-12-22-retrospectiva-optimizacion.md`](frontier-2026-12-22-retrospectiva-optimizacion.md) — retrospectiva y plan de optimización.
- [`frontier-2026-12-22-compile-last-agents.md`](frontier-2026-12-22-compile-last-agents.md) — compilación diferida en agentes.

## Convenciones

- Fuentes verificadas con lectura real o marcadas `[UNVERIFIED]`; sin fuente no
  hay claim.
- Medidas antes/después y lo no aplicado con motivo.
- `python scripts/check_docs_links.py` valida los enlaces internos también en
  `docs/research/`.
