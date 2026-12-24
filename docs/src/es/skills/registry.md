# Registro de Skills — Swarmind Harness

El sistema tiene **50 skills activas** en `.opencode/skills/`. Cada skill vive
en su directorio con formato dual: `SKILL.md` (completo) y `SKILL.min.md`
(minificado para N1). La fuente de verdad de metadatos y digests es
`.opencode/skills/skills_registry.yaml`.

| Recurso | Uso |
|---|---|
| [Índice generado](INDEX.md) | Tabla completa de las 50 skills (nombre, dominio, trigger, fuente) |
| [Tiers de residencia](tiers.md) | Criterio INSTALLED / SAVED / REFERENCE |
| [Otras skills](otras.md) | Skills complementarias sin guía extensa |
| [Agentes y skills](../guide/agentes-y-skills.md) | Cómo las consumen los 26 agentes |

## Contrato PEC universal

Todas las skills incluyen `## PERSONA & CANON`: persona experta, canon de
referencias frontera por especialidad (regla RSF) y regla anti-hedging. El
contrato se valida con:

```bash
python scripts/validate_skills.py --strict
python scripts/apply_pec.py --check
```

## Formato

- `SKILL.md`: frontmatter YAML (`name`, `domain`, `description`, `version`,
  `project_agnostic`), procedimiento, técnicas, comandos y referencias.
- `SKILL.min.md`: versión mínima para carga con contexto limitado.
- `skills_registry.yaml`: registro canónico usado por `gen_docs_index.py`,
  `SkillRouter` y los gates de validación.

## Mantenimiento

```bash
python scripts/gen_docs_index.py --write   # regenera agents/INDEX y skills/INDEX
python scripts/validate_skills.py --strict
python scripts/hash_skills_registry.py     # actualiza digests del registry
```

Los agentes (26) consumen skills vía `SkillRouter` y carga progresiva; el
detalle de delegación está en [Agentes y Skills](../guide/agentes-y-skills.md).
