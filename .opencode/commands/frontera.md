---
description: ciclo frontera adaptativo por stack y docs
---

Tarea: $ARGUMENTS

Invoca `frontier-engineering` (SSOT) y ejecútala adaptándola al proyecto: lee `AGENTS.md`, README/docs, CI y manifiestos; usa `reference/project-adaptation.md` de la skill.

- **Load**: detecta stack/lenguaje, gates y docs; IDP; `scripts/plan.py` y `scripts/knowledge_catalog.py` si existen.
- **Research**: `docs/research/frontier-<fecha>-<tema>.md` o docs proyecto; >=3 hipótesis, fuentes leídas/`[UNVERIFIED]`, gap.
- **Design**: arquitectura, trade-offs e invariantes; `O(.)`/fórmulas solo si aplica (algorítmico/numérico).
- **Spec**: spec/ADR/FDD según convención del repo; ACs testeables; solo si Δquality>0 ∧ Δcost<0.
- **TDD**: gates del stack y de AGENTS/CI; no ejecutes gates de otro lenguaje; documenta tooling ausente y evidencia (rojo→verde, PBT/mutantes si aplica).
- **Docs**: README/docs reales; CHANGELOG/roadmap/MEJORAS/ADR solo si existen o son convención; commit convencional si aplica y `publish.py`/push si existe.

Cierra con evidencia real (exit/pass rate) y no aplicado con motivo. Sin secretos ni rutas personales. Memoria: search/feedback con `scripts/knowledge_catalog.py` si existe.
