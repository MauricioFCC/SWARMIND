# Frontier Research — Agentes y skills dentro del flujo pstack (2026-12-08)

- **Entrada:** tarea explícita: anexar/actualizar agentes y skills para
  integrarlos con el flujo de pstack.
- **Skill:** `frontier-engineering`.
- **Base previa:** `docs/specs/quality-pyramid.md` §9 (principios y playbooks),
  ADR-0113, `docs/research/frontier-2026-12-08-slop-quality.md` (anexo pstack).

## 1. Load (IDP)

| Activo | Estado | Decisión |
|---|---|---|
| `.opencode/skills/frontier-engineering/` | SSOT del ciclo (6 fases con marcadores testeados) | editar (añadir paso 0) |
| `.opencode/skills/agent-rigor/` | disciplina pre-merge | editar (checks en el diff) |
| `.opencode/agents/*.md` (26 base) | frontmatter + flujo + auto-detección | editar 5 críticos |
| `.opencode/agents/*.agent.min.md` | generados por `harness/scripts/compile_agents.py` | regenerar, no editar |
| `.opencode/skills/*/SKILL.min.md` | generados por `harness/scripts/compile_skills.py` | regenerar |
| `scripts/plan.py`, `feature_check.py`, `review_rules.py` | implementados en 11.104/11.105 | cablear |
| Tests de contrato | `test_frontier_cycle_contract`, `test_opencode_config_sync`, `test_docs_image`, `validate_skills --strict` | no romper |

No se crea un skill nuevo: la cuenta (50 skills/26 agentes) está verificada en
README, índice generado, `project_config.yaml` y tests; duplicar el flujo en
otro skill violaría IDP.

## 2. Research SOTA

| Fuente | URL | Aporte |
|---|---|---|
| pstack guide — route work | https://raw.githubusercontent.com/cursor/plugins/main/pstack/docs/guide/02-poteto-mode.md | un router elige el playbook; el usuario da goal + criterio de done |
| pstack guide — make it yours | https://raw.githubusercontent.com/cursor/plugins/main/pstack/docs/guide/09-make-it-yours.md | `/correct` convierte errores repetidos en check; los agents cargan el modo como contexto |
| Agent Skills spec | https://agentskills.io/specification | frontmatter, descripción pushy, progressive disclosure |
| Anthropic best practices | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices | descripción con disparadores; contenido conciso; no duplicar |
| ADR-0113 (SWARMIND) | `docs/adr/adr-0113-piramide-confianza-2026.md` | pirámide: API > checks > tipos/tests > runtime > prosa |

## 3. Hipótesis

Criterios: descubribilidad (¿lo carga el agente?), coste de contexto,
mantenibilidad (¿drift?), verificabilidad y duplicación (IDP).

| H | Hipótesis | Descubribilidad | Coste | Drift | Verificable | IDP | Veredicto |
|---|---|---|---|---|---|---|---|
| H1 | Nuevo skill `pstack-flow` | Alta | Medio (nuevo skill + README/índice/config/tests) | Bajo | Sí | Duplica el frontier skill | **Rechazada** |
| H2 | Actualizar skills de flujo + 5 agentes críticos con bloque corto que llama al CLI | Alta (se carga con el agente) | Bajo (~5 líneas/agente) | Bajo (test de cableado) | Sí | No | **Aceptada** |
| H3 | Solo `AGENTS.md` | Baja | 0 | Medio | No | No | **Rechazada** |
| H4 | Codegen de un anexo por agente desde `PLAYBOOKS` | Media | Alto (build step, regeneración) | Alto | Sí | No | **Rechazada** (YAGNI) |

## 4. Gap analysis

| Capacidad pstack | Estado | Gap |
|---|---|---|
| Router por intención | `scripts/plan.py` (11.105) | ningún agente/skill lo invoca |
| Evidencia por paso | `feature_check.py` | no está en el flujo de los agentes |
| Corrección → check | `review_rules.py --diff` | solo en el hook local |
| Principios citables | `principles.py` (24) | no se piden en las respuestas de los agentes |

## 5. Diseño

- `frontier-engineering/SKILL.md`: **Paso 0** antes de Load — enrutar con
  `plan.py`, evidencia con `feature_check.py`, diff con `review_rules.py` y
  citar principios. ≤8 líneas, sin repetir los 24 principios.
- `agent-rigor/SKILL.md`: los tres comandos como parte de la disciplina
  pre-merge (checks deterministas antes del juicio).
- 5 agentes críticos (`coordinator`, `builder`, `reviewer`, `guardian`,
  `qa-engineer`): bloque `## Flujo pstack` de 4 líneas al final del prompt;
  `compile_agents.py` propaga a `.agent.min.md`.
- Complejidad: O(1) por archivo (texto); +≈40 tokens por agente cargado.

## 6. Fuentes verificadas

- https://raw.githubusercontent.com/cursor/plugins/main/pstack/docs/guide/02-poteto-mode.md
- https://raw.githubusercontent.com/cursor/plugins/main/pstack/docs/guide/09-make-it-yours.md
- https://agentskills.io/specification
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- https://github.com/cursor/plugins/tree/main/pstack

`[UNVERIFIED]`: ninguno en este anexo; los playbooks y principios ya se
verificaron en el ciclo 11.105.
