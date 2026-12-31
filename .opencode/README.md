# .opencode - Sistema multi-agente de SWARMIND

> Fuente unica (SSOT) de agentes, skills, comandos y doctrina para OpenCode.
> La configuracion de runtime vive en `.opencode/opencode.json` y se propaga al
> PC con `python scripts/publish.py` (`~/.config/opencode`).

## Estado actual

- **26 agentes** base en `agents/` (todos con `mode` lanzable: `subagent`/`all`;
  el `coordinator` es `all` y gobierna el fan-out).
- **50 skills** en `skills/` (`SKILL.md` + `SKILL.min.md`, registro y digest en
  `skills_registry.yaml`; validar con `python scripts/validate_skills.py --strict`).
- **9 comandos** personalizados en `commands/`.
- Memoria central en `Memory_Proyects/data` con **RuscaDB** (catalogo
  `knowledge_catalog`, FTS/grafo y feedback de uso).
- Contexto: `AGENTS.md` global + proyecto, `instructions` de
  `.opencode/opencode.json` (`core/base_principles.min.md`), plugin
  `plugins/compaction-context.js` y guia de uso `docs/src/es/guide/como-usar.md`.

## Estructura

```text
.opencode/
  agents/      # 26 agentes base (coordinator, builder, scientist, guardian, ...)
  skills/      # 50 skills + skills_registry.yaml
  commands/    # 9 comandos slash (dispatch, frontera, map, memoria, mcp, patch-free, re, run, ver)
  core/        # base_principles*.md, fde_principles.md, guardrails, router
  config/      # project_config.yaml, routing_rules.yaml, token_budgets.yaml
  plugins/     # compaction-context.js (OpenCode V2)
  opencode.json # instrucciones, permisos, MCP, modelos, compaction
  federated/   # estado de memoria federada (tests lo aislan)
```

## Comandos personalizados

| Comando | Uso | Referencia |
|---|---|---|
| `/frontera <tarea>` | Ciclo frontera adaptativo por stack/lenguaje y docs reales (load -> research -> design -> spec -> TDD -> docs) | `skills/frontier-engineering/` |
| `/dispatch <tarea>` | Plan de agente + skills + MCP + check VER | `scripts/plan.py`, `scripts/feature_check.py` |
| `/memoria <consulta>` | Buscar en catalogo global, registrar feedback y revisar gaps | `scripts/knowledge_catalog.py` |
| `/map <consulta>` | RepoMap de simbolos acotado por tokens | `scripts/swarmind.py map` |
| `/run <comando>` | Ejecuta comando y comprime su salida | `scripts/swarmind.py run` |
| `/mcp <tarea>` | Servers MCP recomendados desde la SSOT | `harness/tools_sandbox/mcp_servers.yaml` |
| `/ver <cambio>` | Verificacion obligatoria con evidencia real | `scripts/feature_check.py`, `validate_skills.py` |
| `/re <objetivo>` | Ingenieria inversa con evidencia y handoff | `harness.reverse_engineering` |
| `/patch-free <instruccion>` | Micro-edicion con `beam-patcher` | `agents/beam-patcher.md` |

Los comandos usan `$ARGUMENTS` (unico placeholder soportado por OpenCode);
su contrato ejecutable vive en
`harness/tests/test_opencode_commands_contract.py` y
`harness/tests/test_opencode_runtime_contract.py`.

## Comandos nativos de consola OpenCode

En la TUI: `@archivo` adjunta contexto, `!comando` ejecuta shell en la sesion,
`/` abre comandos; nativos utiles: `/new`, `/sessions`, `/models`, `/agents`,
`/undo`, `/redo`, `/editor`, `/btw`.

## Memoria global (MEM)

```bash
python scripts/knowledge_catalog.py search "<tema>"
python scripts/knowledge_catalog.py feedback "<tema>" --ids <ids> --outcome useful|stale|missing --note "..."
python scripts/knowledge_catalog.py gaps
```

`scripts/sync_opencode_global.py` y `scripts/publish.py` sincronizan agents,
skills, core, commands, AGENTS.md, MCP y la estructura de `Memory_Proyects`.

## Gates y verificacion

```bash
python scripts/xtask.py check --skip tests
python -m pytest harness/tests -q
python scripts/validate_skills.py --strict
python scripts/check_docs_consistency.py
```

Principios aplicables: `CLR`, `ORT`, `STD`, `AUT`, `IDP`, `SPE`, `GATE`, `TST`.
