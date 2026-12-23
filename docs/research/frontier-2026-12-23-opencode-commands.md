# Frontier Research - Comandos OpenCode, contexto, memoria global y tests recursivos

> Fecha: 2026-12-23. Ciclo frontera: OpenCode custom commands + contexto +
> memoria global + tests de recursion y principios Go aplicables.
> Alcance: `.opencode/commands/`, `.opencode/README.md`, guias de uso,
> specs de frontera/recursion, tests de contrato y `test_bounded_recursion.py`.

## 1. Inventario medido (antes)

| Activo | Estado medido |
|---|---|
| `.opencode/commands/*.md` | 6 comandos: `dispatch`, `frontera`, `mcp`, `patch-free`, `re`, `ver` |
| Contrato runtime de comandos | `test_opencode_runtime_contract.py` solo exige `mcp`, `dispatch`, `ver` y `description` |
| `patch-free.md` | usa `$MODEL` en el cuerpo; OpenCode no define ese placeholder |
| `mcp.md` | cita `experimental.mcp_timeout` (V1); el contrato V2 vigente es `mcp.timeout.{catalog,execution}` >= 90000 ms |
| Memoria global | `knowledge_catalog.py search` responde; no existe comando `/memoria` que cierre search -> feedback -> gaps |
| `.opencode/README.md` | desactualizado: 5 agentes, 10 skills, 394 tests, LanceDB, seccion Commands sin slash commands |
| `docs/src/es/guide/como-usar.md` | declara 49 skills; no documenta comandos slash personalizados |
| `docs/src/es/guide/agentes-y-skills.md` | declara 35 skills / 22 agentes / v3.1.0 / 2026-09-08 |
| `docs/specs/frontier-cycle.md` | cita `fail_under = 62` y "44 skills" (reales: 80 y 50) |
| `docs/specs/recursive-harness-optimization.md` | estado `proposed` aunque `bounded_recursion` y `reflection_memory` existen |
| `test_bounded_recursion.py` | 5 tests de ejemplo, sin PBT ni invariantes de presupuesto |
| `test_principles_go.py` | cubre la doctrina N1/base; no habia contrato Go aplicado a comandos/docs |
| Conteo real | 26 agentes base, 50 skills con `SKILL.md`, 7 comandos tras `/memoria` |

## 2. Research externo (hipotesis comparadas)

Fuentes leidas el 2026-12-23:

| Fuente | Estado | Hallazgo relevante |
|---|---|---|
| OpenCode Commands - https://opencode.ai/docs/commands/ | `[VERIFIED]` (página leída) | Descubre `*.md` en `.opencode/commands/` y `~/.config/opencode/commands/`; frontmatter acepta `description`, `agent`, `model`, `subagent`, `subtask` (no `template` en Markdown); `$ARGUMENTS` y `$1..$N` son los placeholders; el proyecto pisa al global; no existe `$MODEL`. |
| OpenCode Instructions - https://opencode.ai/docs/rules/ | `[VERIFIED]` (página leída) | `AGENTS.md` global + proyecto se combinan en orden; `instructions` de config carga después; archivos anidados se descubren al leer; conviene mantener guía corta por ámbito. |
| OpenCode TUI - https://opencode.ai/docs/cli/tui/ | `[VERIFIED]` (página leída) | `@` adjunta archivos al contexto, `!` ejecuta shell en la sesión, `/` lista comandos; comandos nativos: `/new`, `/sessions`, `/models`, `/agents`, `/undo`, `/redo`, `/editor`, `/btw`. |
| Agent Skills spec - https://agentskills.io/specification | `[VERIFIED]` (página leída) | `SKILL.md` usa frontmatter `name` + `description` (<=1024) y progressive disclosure; mantener referencias a un nivel y `SKILL.md` < 500 lineas. |
| Effective Go - https://go.dev/doc/effective_go | `[VERIFIED]` (página leída) | Claridad, interfaces pequenas, composicion y stdlib primero; base para CLR/ORT/STD/AUT ya en `base_principles.md` v4.1.0. |
| Research local Go - `docs/research/frontier-2026-11-30-go-principles.md` | `[VERIFIED]` (archivo local) | Mapeo GO1..GO10 -> `CLR`, `ORT`, `STD`, `AUT` y no-objetivos. |
| Research previo pstack - `docs/research/frontier-2026-12-08-pstack-wiring.md` | `[VERIFIED]` (archivo local) | `scripts/plan.py`/`feature_check.py`/`review_rules.py` deben estar cableados en agentes/skills; faltaba en comandos slash. |

### Hipotesis evaluadas

Criterios: accuracy (detecta el problema real), latency (coste en ejecucion de
tests/agente), scalability (crece con comandos/archivos), robustness (falsos
positivos), reproducibility (Windows/Linux, sin red).

| H | Hipotesis | Accuracy | Latency | Scalability | Robustness | Reproducibility | Decision |
|---|---|---|---|---|---|---|---|
| H1 | Contrato ejecutable de comandos: frontmatter permitido, `$ARGUMENTS`, sin placeholders no soportados, paths referenciados existentes, descripciones unicas | Alta: atrapa `$MODEL`, `experimental.mcp_timeout`, comandos sin `$ARGUMENTS` y enlaces rotos | Baja: O(C) texto, ~ms | Lineal por comando | Alta: reglas derivadas de la doc oficial; paths con `<...>` se ignoran | Alta: solo stdlib + PyYAML ya usado | **Implementar** |
| H2 | Comando dedicado `/memoria` (search -> feedback -> gaps) en vez de duplicar la doctrina MEM en cada comando | Alta: cierra el ciclo de memoria global y hace visible el CLI | Baja: una pagina de prompt; CLI existente | Alta: un solo punto de entrada | Media-alta: el comando cita comandos reales y ids; el feedback es responsabilidad del agente | Alta: `knowledge_catalog.py` determinista salvo store | **Implementar** |
| H3 | Reescribir `.opencode/README.md` y corregir conteos en guias/specs con contrato de docs (26/50, 7 comandos, V2 timeout) | Alta: elimina claims legacy que confunden al agente | 0 runtime; test O(1) | Alta | Alta: asserts de substrings canonicos | Alta | **Implementar** |
| H4 | PBT + invariantes en recursion (`len(history)<=max_depth`, `depth_used<=max_depth`, `tokens_used<=max_tokens+100`, early-stop acotado) en vez de solo ejemplos | Alta: cubre bordes `max_depth=0`, `patience=0`, budgets aleatorios | Baja: 40-60 ejemplos por property (<1 s) | Alta | Alta: `deadline=None`, deterministico | Alta: Hypothesis fijado en lock | **Implementar** |
| H5 | Crear skill nueva de comandos/Go o duplicar principios | Baja: duplica doctrina (`IDP`), aumenta contexto | Media | Baja | Baja (drift) | Media | **Descartar** |

### Gap analysis

| Gap | Evidencia | Accion |
|---|---|---|
| Placeholder `$MODEL` en `/patch-free` | `patch-free.md`; docs oficiales solo `$ARGUMENTS`/`$N` | Reemplazar por texto que apunte al `model` del agente |
| Timeout V1 en `/mcp` | `mcp.md` cita `experimental.mcp_timeout`; `mcp_opencode.py` usa `mcp.timeout.*` | Corregir a V2 y 90000 ms |
| `/frontera` no menciona memoria ni `scripts/plan.py` | research pstack + AGENTS MEM | Agregar fila compacta sin pasar de 1200 chars |
| Sin `/memoria` | `knowledge_catalog.py` existe y se usa manualmente | Crear comando y documentarlo |
| Docs desactualizadas | `.opencode/README.md`, guias, `frontier-cycle.md` | Corregir counts, comandos, `fail_under=80`, estado recursion |
| Tests de recursion solo ejemplos | `test_bounded_recursion.py` | Agregar PBT y bordes |
| Principios Go sin prueba en comandos | `test_principles_go.py` solo N1 | Agregar clase CLR/ORT/STD/AUT a contrato de comandos |
| Memoria global sin feedback del ciclo | `knowledge_catalog.py stats` con usage registrado | Ejecutar `feedback` con ids de la busqueda y dejarlo como evidencia |

## 3. Diseno medido (antes -> despues)

- **Comandos (`O(C)` texto, C=7)**: `/memoria` nuevo; `/frontera`, `/dispatch`,
  `/ver`, `/mcp`, `/patch-free` ajustados. Coste de contexto: +~600 chars en
  `/memoria`, +~100 en `/frontera`, +~80 en `/dispatch`, +~80 en `/ver`; total
  < 5.5 KB para 7 comandos (progressive disclosure: solo se carga el invocado).
- **Contrato (`O(archivos)` por test, ~ms)**: `test_opencode_commands_contract.py`
  valida metadatos, argumentos, placeholders, paths, tamano, ortogonalidad
  (descripciones/cuerpos unicos) y doctrina Go aplicada; `TestComandosOpenCode`
  exige los 7 nombres.
- **Docs (`O(1)`)**: `.opencode/README.md` reescrito; guias y specs corregidas
  con counts reales medidos: 26 agentes, 50 skills, 7 comandos, 80% coverage.
- **Recursion (`O(1)` por iteracion, bucle acotado por `max_depth`)**:
  invariantes PBT sobre `RecursionBudget` y `BoundedRecursion`; coste <1 s.
- **Memoria**: `/memoria` conecta `search -> feedback -> gaps`; no se modifica
  el store global salvo el `feedback` prescrito en AGENTS.md (MEM).

## 4. Formulas e invariantes

- Limites de recursion: `depth_used <= max_depth`,
  `len(history) <= max_depth`, `tokens_used <= max_tokens + 100` (ultimo paso
  puede sobrepasar en un bloque de 100 tokens antes de comprobar `exhausted`).
- Early-stop: con score constante y `patience >= 1`, iteraciones <=
  `patience + 1` y `stopped_reason == "early_stop_convergence"`.
- Comandos: `tamano(cmd) <= 1600` chars, `len(description) <= 160`, cada
  `$ARGS` contiene `$ARGUMENTS` (excepto frontmatter) y todo path explicito
  referenciado existe en el repo o es un patron con `<...>`.
- Coste de tests: `O(sum(len(comando)) + C * len(paths))`, sin red ni LLM.
