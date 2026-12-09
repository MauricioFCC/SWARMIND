# Frontier Research — CLI unificado para ahorro de tokens (2026-12-09)

- **Entrada:** enriquecer la CLI con lo más usado (comandos, playbooks, tests,
  artefactos) y lo que falta, aplicando métodos Go y midiendo ahorro de tokens.
- **Skill:** `frontier-engineering`.

## 1. Load (IDP)

| Activo | Qué hace | ¿Duplicar? |
|---|---|---|
| `scripts/plan.py` | router de playbooks | no: se delega |
| `scripts/feature_check.py` | evidencia de features | no |
| `scripts/review_rules.py` | correcciones recurrentes | no |
| `scripts/cli_audit.py` | contrato de CLI | no |
| `scripts/canary.py` | canary de prompts/skills | no |
| `scripts/blind_review.py` | paquete de revisión ciega | no |
| `scripts/verify_swarmind_setup.py` | salud del setup | no |
| `harness/run_commands` | comandos `!` del REPL | no (otra superficie) |

Hay siete utilidades sueltas: el agente debe recordar rutas y flags, y a menudo
lee más contexto del necesario. **Gap: una fachada única + un paquete de
contexto con presupuesto de caracteres.**

## 2. Research SOTA

| Fuente | URL | Aporte |
|---|---|---|
| Go at Google (SPLASH 2012) | https://go.dev/talks/2012/splash.article | un binario, comandos ortogonales, salida predecible |
| Go Proverbs | https://go-proverbs.github.io/ | «clear is better than clever», «a little copying…» |
| cli-for-agent (Cursor/Lauren Tan) | https://raw.githubusercontent.com/poteto/plugins/main/cli-for-agent/README.md | flags no interactivos, help con ejemplos, `--json`, `--dry-run`, errores accionables |
| Anthropic, *Effective context engineering* | https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents | presupuesto de contexto, curar antes de truncar |
| Agentless (arXiv 2407.01489) | https://arxiv.org/abs/2407.01489 | pipeline simple y determinista > orquestación compleja |

## 3. Hipótesis

| H | Hipótesis | Δtokens | Δcalidad | Coste | Veredicto |
|---|---|---|---|---|---|
| H1 | Fachada `swarmind` que delega en las utilidades existentes | −(exploración y flags) | Alta (descubribilidad) | Bajo | **Aceptada** |
| H2 | `brief` con presupuesto de caracteres (spec+diff+riesgos) | Alto: sustituye leer spec y diff completos | Media | Bajo | **Aceptada** |
| H3 | `test` que ejecuta pytest y muestra solo el resumen | Medio | Media | Bajo | **Aceptada** |
| H4 | Reimplementar lógica dentro del CLI | 0 | Baja (drift) | Alto | **Rechazada** (IDP) |
| H5 | Asistentes interactivos (wizards) | Negativo | Baja | Medio | **Rechazada** (bloquea agentes) |

## 4. Diseño

- `scripts/swarmind.py` — fachada con subcomandos **ortogonales** que importan
  los módulos existentes: `plan`, `brief`, `evidence`, `audit`, `review`,
  `doctor`, `test`. Sin lógica duplicada; exit 0/1/2; `--json` donde aplica.
- `harness/quality/context_brief.py` — paquete de contexto determinista:
  título, criterios de aceptación, diffstat por archivo, riesgos (tests
  tocados, rutas sensibles, diff grande), extracto acotado; reporta
  `input_chars`, `output_chars` y `saved_pct`.
- Presupuesto: `max_chars` (default 4 000). El truncado es explícito
  (`[TRUNCADO: N]`) y nunca silencioso. Estimación de tokens ≈ chars/4.

Complejidad: `O(|spec| + |diff|)`; memoria `O(budget)`.

## 5. Fuentes verificadas

- https://go.dev/talks/2012/splash.article
- https://go-proverbs.github.io/
- https://raw.githubusercontent.com/poteto/plugins/main/cli-for-agent/README.md
- https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- https://arxiv.org/abs/2407.01489

`[UNVERIFIED]`: el ahorro real de tokens en una sesión completa no se puede
medir sin telemetría de modelo; se mide el ahorro de **caracteres de contexto**
de forma determinista.
