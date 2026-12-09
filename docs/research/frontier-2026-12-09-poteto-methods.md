# Frontier Research — Métodos de Lauren Tan (poteto) vs papers y SWARMIND (2026-12-09)

- **Entrada:** repos de `github.com/poteto`, búsqueda de sus charlas y ecosistema
  de plugins; comparar sus métodos con papers/metodologías y decidir qué anexar.
- **Skill:** `frontier-engineering`.

## 1. Load (IDP)

| Activo | Estado | Decisión |
|---|---|---|
| `harness/quality/` (pstack, playbooks, canary) | implementado 11.105–11.110 | reutilizar |
| `harness/evolve_loop/reflection_memory.py` | Reflexion (arXiv 2303.11366) ya implementado | no duplicar |
| `dream_replay.py`, `procedural_memory.py`, `skill_generator.py` | bucle de mejora existente | no duplicar |
| `blind_review.py` + `review_rules.py` | revisión ciega y checks | reutilizar |
| `scripts/*.py` | CLIs que los agentes ejecutan | **gap: sin contrato de CLI para agentes** |

## 2. Repos y métodos (leídos)

| Repo | Qué es | Método |
|---|---|---|
| `poteto/plugins` | marketplace de plugins de Cursor | plugins con manifiesto y skills |
| `pstack` | stack de skills de Lauren Tan | router `/poteto-mode` + 22 playbooks + 24 principios (ya integrado) |
| `brainmaxxing` | memoria persistente markdown (vault Obsidian) + 6 skills | bucle `reflect` → `meditate` → `ruminate`; `plan`/`review` |
| `poteto/noodle` | orquestación de agentes basada en skills, en Go | skills como unidad, orquestación fuera del modelo |
| `plugins/cli-for-agent` | skill de diseño de CLIs para agentes | flags no interactivos, help con ejemplos, stdin, errores accionables, idempotencia, `--dry-run` |
| `plugins/orchestrate` | fan-out con planners/workers/verifiers | reconciliación desde disco/git, sin estado largo del agente |
| `plugins/thermos` | revisión «termo-nuclear» | dos subagentes en paralelo (correctness/security + calidad dura) y síntesis deduplicada |
| `plugins/continual-learning` | actualización incremental de `AGENTS.md` | hook `stop`, solo transcripts nuevos, edición en sitio, sin metadatos ruidosos |

La búsqueda de YouTube (`search_query=lauren+tan+popeto`) no se sirve sin
JavaScript: `[UNVERIFIED]`; se cubrió con los repos y la transcripción de pstack
del ciclo 11.105. Los docs de noodle (`noodle-run.github.io`) devolvieron 404:
`[UNVERIFIED]`; se usa el README.

## 3. Comparación con papers y metodologías

| Método (poteto) | Paper / metodología | Qué dice la evidencia | SWARMIND |
|---|---|---|---|
| `reflect` (brainmaxxing) | Reflexion, arXiv:2303.11366 | reflexión verbal persistida mejora tareas posteriores | `ReflectionMemory` ya existe |
| `ruminate` / `meditate` | ExpeL, arXiv:2308.10144; Voyager, arXiv:2305.16291 | destilar experiencias y mantener una librería de skills | `dream_replay`, `procedural_memory`, `skill_generator` |
| Router + playbooks | Agentless, arXiv:2407.01489 | pipelines simples y deterministas superan multi-agente complejo en coste/éxito | `plan.py` + playbooks |
| `orchestrate` (fan-out con verificación) | Agentless (contrapunto) | el fan-out debe justificar su coste | `BoundedParallelExecutor` + gates |
| `thermos` (doble rúbrica) | Revisión de código a escala (Claude/CodeRabbit) | dos revisores independientes + dedupe | `blind_review` (una rúbrica) |
| `cli-for-agent` | Diseño de interfaces para agentes (no paper; práctica de la industria) | un CLI interactivo bloquea al agente | **sin contrato ni auditoría** |
| `continual-learning` | AGENTS.md incremental | actualizar solo bullets que cambian evita ruido | `knowledge_catalog feedback` + skills, sin hook |

## 4. Gap analysis

| Capacidad | Estado | Gap real |
|---|---|---|
| Memoria/reflexión | cubierto | ninguno (Reflexion ya está) |
| Router/playbooks | cubierto | ninguno |
| Fan-out acotado | cubierto | ninguno |
| Revisión dual | parcial | segunda rúbrica (calidad) sin integrar |
| **CLI para agentes** | **ausente** | no hay auditoría de flags/help/errores/dry-run |
| Aprendizaje incremental de AGENTS.md | parcial | sin hook de transcripts (riesgo de ruido) |

## 5. Hipótesis

| H | Hipótesis | Δcalidad | Δcoste | Verificable | Veredicto |
|---|---|---|---|---|---|
| H1 | Añadir auditoría determinista de **CLI para agentes** (`cli_contract`) | Alta: evita CLIs que bloquean o no dicen cómo fallar | Bajo (O(L) por script) | Sí (strict gate) | **Aceptada** |
| H2 | Segunda rúbrica de revisión (calidad) en paralelo a correctness | Media | Medio (más tokens) | Parcial | **Aplazada** |
| H3 | Hook de aprendizaje incremental de AGENTS.md | Media | Medio (riesgo de ruido) | Difícil | **Aplazada** |
| H4 | Portar noodle (orquestación en Go) | Baja | Alto | — | **Rechazada** (ya hay orquestador) |
| H5 | Duplicar brainmaxxing completo | Baja | Alto | — | **Rechazada** (Reflexion/ExpeL cubiertos) |

## 6. Diseño (H1)

`harness/quality/cli_contract.py`:

- Reglas deterministas por script:
  - **ERROR**: `input(`/`getpass` sin `--non-interactive`/`--yes` (bloquea agentes).
  - WARN: operación destructiva sin `--dry-run`; sin `--json`; sin `Uso:`/`Exit:`;
    sin errores accionables (`WHAT:`/`parser.error`).
- `audit_text(path, text)`, `audit_paths(paths)`, `render(issues)`,
  `has_errors(issues)`.
- CLI `scripts/cli_audit.py --paths scripts [--strict] [--json]`:
  exit 0 (informativo), 1 con `--strict` y hallazgos, 2 uso inválido.

Complejidad: O(L) por archivo con regex lineales; sin dependencias.

## 7. Fuentes verificadas (2026-12-09)

- https://github.com/poteto (perfil y repos vía API)
- https://github.com/poteto/plugins (README y plugins)
- https://github.com/poteto/brainmaxxing
- https://github.com/poteto/noodle
- https://raw.githubusercontent.com/poteto/plugins/main/cli-for-agent/README.md
- https://raw.githubusercontent.com/poteto/plugins/main/orchestrate/README.md
- https://raw.githubusercontent.com/poteto/plugins/main/thermos/README.md
- https://raw.githubusercontent.com/poteto/plugins/main/continual-learning/README.md
- https://arxiv.org/abs/2303.11366 (Reflexion)
- https://arxiv.org/abs/2308.10144 (ExpeL)
- https://arxiv.org/abs/2305.16291 (Voyager)
- https://arxiv.org/abs/2407.01489 (Agentless)

`[UNVERIFIED]`: resultados de búsqueda de YouTube y documentación de noodle
(404); no se usan como evidencia de una decisión.
