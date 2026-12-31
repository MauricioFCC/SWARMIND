# Spec — Cableado de agentes y skills al flujo pstack

> Estado: **nueva** (2026-12-08, ciclo pstack wiring).
> Dueño: `.opencode/skills/frontier-engineering`, `.opencode/skills/agent-rigor`,
> `.opencode/agents/`.
> Research: `docs/research/frontier-2026-12-08-pstack-wiring.md`.

## 1. Objetivo

Que los agentes y skills que ya existen **usen** el flujo pstack implementado en
11.104/11.105 (router de playbooks, evidencia de features, correcciones →
checks), sin crear doctrina nueva ni duplicar el ciclo.

## 2. Problema

`scripts/plan.py`, `scripts/feature_check.py` y `scripts/review_rules.py`
existen y están testeados, pero ningún agente ni skill los invoca: el flujo no
se aplica salvo que el operador lo recuerde. La doctrina vive en un solo lugar
(la SSOT), pero falta el cableado que la activa en el punto de uso.

## 3. Diseño

| Superficie | Cambio | Coste |
|---|---|---|
| `frontier-engineering/SKILL.md` | **Paso 0**: enrutar con `plan.py`, evidencia con `feature_check.py`, diff con `review_rules.py`; citar principios | +8 líneas |
| `agent-rigor/SKILL.md` | los 3 comandos como checks pre-merge | +6 líneas |
| `agents/{coordinator,builder,reviewer,guardian,qa-engineer}.md` | sección final `## Flujo pstack` (4 líneas) | +4 líneas/agente |
| `.agent.min.md` / `SKILL.min.md` | regenerados por sus compiladores | 0 manual |

No se crea skill nuevo (IDP + la cuenta 50/26 está verificada por tests).

## 4. Criterios de aceptación

- **AC-PW1** — `frontier-engineering/SKILL.md` contiene `scripts/plan.py`,
  `scripts/feature_check.py`, `scripts/review_rules.py` y la palabra
  `playbook`, sin perder los marcadores de fase (`Load`, `Research`, `Design`,
  `Spec`, `TDD`, `Docs`).
- **AC-PW2** — **Todos** los agentes base (`*.md`, 26) contienen el bloque
  `## Flujo SWARMIND` entre marcadores (`<!-- flujo-swarmind:start/end -->`) con
  `scripts/plan.py` y `scripts/feature_check.py`; `scripts/wire_agents.py
  --check` no detecta drift.
- **AC-PW3** — `agent-rigor/SKILL.md` referencia los tres comandos.
- **AC-PW4** — `validate_skills.py --strict` pasa; `project_config.yaml`
  mantiene 50 skills y la lista completa; los índice de docs no derivan.
- **AC-PW5** — Los `.agent.min.md` regenerados conservan la sección `## Flujo
  SWARMIND` para los 26 agentes.
- **AC-PW6** — Un mutante que borra `scripts/plan.py` de un agente rompe
  `test_pstack_wiring`; el bloque mide ≤6 líneas por agente (sin duplicar los
  24 principios).

## 5. Propiedades

- **P1 (idempotencia)**: regenerar `compile_agents.py` dos veces produce el
  mismo `.agent.min.md` (sin drift).
- **P2 (no duplicación)**: el bloque de agente referencia CLI/IDs y no enumera
  los 24 principios (≤6 líneas, sin la palabra `laziness-protocol`).

## 6. Complejidad

O(1) por archivo (texto). Contexto: +≈40 tokens por agente cargado; el skill
`frontier-engineering` +≈90 tokens. Sin dependencias nuevas.

## 7. No aplicado

- **Skill nuevo `pstack-flow`**: duplicaría el ciclo y obligaría a tocar
  README/índice/config/tests de conteo (IDP).
- **Codegen de anexos por agente desde `PLAYBOOKS`**: build step y drift para
  un texto de 4 líneas (YAGNI).
- **Editar los 26 agentes**: solo los 5 que gobiernan el flujo; el resto lo
  hereda al cargar el skill o el coordinator.
