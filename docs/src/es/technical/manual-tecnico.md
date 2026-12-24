# Manual Técnico — Swarmind Harness

> Guía técnica concisa del motor. La referencia completa por módulo se genera
> automáticamente en [`../api/README.md`](../api/README.md); la arquitectura
> conceptual está en [`../architecture/swiss-watch.md`](../architecture/swiss-watch.md).

## 1. Visión general

Swarmind es un harness en Python 3.12+ (probado en 3.14) con arquitectura
hexagonal y paquetes por dominio. Los agentes (OpenCode, Claude Code, Codex)
son intercambiables: el harness posee planificación, contexto, permisos,
memoria, routing de modelos y validación.

```text
Usuario / CLI / OpenCode
        │
   Coordinator ──> Planner + complexity router
        │                 │
        ├──> Subagentes especialistas (26 agentes)
        │                 │
        │     Model router (free -> cheap -> frontier)
        │     Skills + memoria (RuscaDB, caché, RAG)
        │     Validación (PBT, mutación, gates, revisión ciega)
        └──> Docs + CHANGELOG + publish (global OpenCode)
```

## 2. Mapa de paquetes

| Paquete | Responsabilidad |
|---|---|
| `harness/orchestrator/` | coordinator, fan-out, planner, delegación, HITL, routing de dificultad |
| `harness/model_router/` | routing de modelos, proveedores, health y fallback |
| `harness/memory_rag/` | RuscaDB local-first, híbrido RRF, cache semántico, memoria federada, knowledge catalog |
| `harness/context/` | RepoMap, playbooks, brief acotado por tokens |
| `harness/quality/` | review rules, contrato CLI, mapas de tests, mutación, compresión de salida |
| `harness/validation/` | blind review, evidencia de fixes, PBT, mutación, verificación |
| `harness/security/` y `harness/guardrails/` | identidad, permisos, guardrails de contenido/tool, sandbox |
| `harness/evolve_loop/` | reflection, Dream-RSI replay, destilación de fallos, evolución de skills |
| `harness/observability/` | trazas, session replay, latencias, harness card |
| `harness/tools_sandbox/` | catálogo MCP, ejecutor y governance de herramientas |
| `harness/scripts/` | automatización de iteración, notas y compactación |

La lista completa de módulos y firmas está en la referencia API generada
(`docs/src/es/api/`) y en [`harness/README.md`](../../../../harness/README.md).

## 3. Memoria y contexto

- **RuscaDB** es el backend persistente local-first (vectores, FTS y grafo);
  vive una sola vez en el entorno global de OpenCode.
- **Memoria de conocimiento** en `Memory_Proyects/data` con el catálogo
  `knowledge_catalog` (`search`, `feedback`, `gaps`).
- **Contexto acotado:** `swarmind map`, playbooks y brief por tokens; los
  skills se cargan con progressive disclosure (`SKILL.min.md` y `SKILL.md`).

Ver [`../guide/opcion-a-ssot-global.md`](../guide/opcion-a-ssot-global.md) y
[`../../../../harness/README.md`](../../../../harness/README.md).

## 4. Comandos operativos

```bash
python scripts/install.py                       # setup + sync global
python -m harness                               # menú interactivo
python harness/run.py "@builder: implementa X"  # delegación directa
python scripts/swarmind.py doctor               # salud en un comando
python scripts/swarmind.py plan "<tarea>"       # playbook + pasos
python scripts/swarmind.py map "<consulta>"     # mapa de símbolos por tokens
python scripts/swarmind.py run -- <cmd>         # ejecuta y comprime salida
python scripts/swarmind.py test --changed       # tests afectados por git status
python scripts/xtask.py check --skip tests      # 20 gates estáticos
python scripts/publish.py                       # push + sync global + verify
```

## 5. Referencia API generada

La documentación por módulo se genera con Griffe (AST, sin ejecutar código):

```bash
python scripts/gen_docs_api.py                  # todo el árbol harness/
python scripts/gen_docs_api.py --package memory_rag
python scripts/gen_docs_api.py --dry-run        # simula sin escribir
python scripts/check_docs_links.py              # valida docs públicos
```

- Recorre submodules recursivamente y omite privados y `tests`.
- Escribe un `.md` por módulo público + índice por paquete.
- Limpia `.md` obsoletos con cabecera generada.
- Todos los enlaces internos quedan verificados por el gate de docs.

## 6. Testing y gates

| Gate | Comando |
|---|---|
| Suite local (~8.8k tests) | `uv run python -m pytest harness/tests/ -q` |
| Tests dirigidos | `uv run python -m pytest harness/tests/test_<modulo>.py -q` |
| Tests afectados | `python scripts/swarmind.py test --changed` |
| Gates estáticos (20) | `python scripts/xtask.py check --skip tests` |
| Docs | `python scripts/check_docs_links.py` · `python scripts/check_docs_consistency.py` |
| Skills/agentes | `python scripts/validate_skills.py --strict` |
| Mutación scopeada | `python scripts/mutation_population.py --packages harness/kernel --gate` |

## 7. Documentación relacionada

- [Arquitectura Swiss Watch](../architecture/swiss-watch.md)
- [Cómo usar Swarmind](../guide/como-usar.md)
- [Agentes y skills](../guide/agentes-y-skills.md)
- [Guía de testing](../development/testing-guide.md)
- [Estado y roadmap](../roadmap/estado.md)
- [README raíz](../../../../README.md)
