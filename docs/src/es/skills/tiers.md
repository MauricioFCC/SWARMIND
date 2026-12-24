# Tiers de Residencia de Skills — @skills en SWARMIND

> Fuente: paper **"@skills: Attention Is All You Have"** (arXiv:2608.12610) +
> ADR-0053 (`harness/context/skill_residency.py`) + SkillsBench (retrieval
> colapsa 29.6%@5 -> 3.3%@100).

## El problema

Cada skill instalada paga **50–280 tokens en CADA mensaje** (standing tax) y
compite por **<100 slots confiables de auto-trigger**. Con **50 skills** y el
modelo install-all el contexto se satura y baja la precisión de selección.

## Los tres tiers

| Tier | Costo residente | Cuándo |
|------|-----------------|--------|
| **REFERENCE** | 0 tokens | Se lee en el punto de uso (`@skills:<path>`); long tail, one-offs |
| **SAVED** | 0 tokens | Copia vendida al proyecto (`.atskills/`); playbooks del equipo (10–30) |
| **INSTALLED** | frontmatter (~50–100 tok) | Solo lo que debe disparar sin ser pedido; **máximo 10** |

## Recomendación vigente (2026-12-23, 50 skills, PEC universal)

- **INSTALLED (≤10):** uso diario del harness: `architecture`,
  `security-audit`, `data-science`, `evolve`, `frontend-uiux`, `rust-lang`,
  `devops-infra`, `swarm-release-ops`, `atdd-spec`, `quant-trading` (ajustar
  por proyecto).
- **REFERENCE (resto, incl. `agent-rigor`):** dominio y long tail, invocación
  explícita por nombre.
- **PEC universal (ADR-0072):** todas las skills llevan `PERSONA & CANON`; el
  canon aplica igual en REFERENCE que en INSTALLED (se lee al punto de uso).
- **Fusionadas:** `responsive-ui` -> `frontend-uiux` v1.2.0 (2026-09-06).

## Auditar

```bash
uv run python -c "
from pathlib import Path
from harness.context.skill_residency import audit_residency, recommend_tiers
rep = audit_residency(Path('.opencode/skills'))
print(rep.total_skills, rep.resident_if_all_tokens, rep.warnings)
"
```

Ver [índice generado](INDEX.md) y [registro](registry.md).
