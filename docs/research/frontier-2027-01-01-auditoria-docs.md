# Research - Auditoría de documentación y drift doc/código (ciclo 11.138)

> Fecha: 2027-01-01. Alcance: docs de SWARMIND (`README.md`, `AGENTS.md`,
> `docs/`, `SETUP.md`, `GUIA_SWARMIND.md`) frente al estado real del repo.

## 1. Fuentes

| Fuente | Tipo | Estado |
|---|---|---|
| https://diataxis.fr/ | Marco de tipos de documento (tutorial, how-to, reference, explanation) | Leída (extracto de búsqueda) |
| https://repowise.dev/blog/guides/documentation-as-code (2026-11-24) | Drift doc/código: referencias `path`, `link`, `anchor`, `command`, `symbol` comprobables contra el árbol | Leída (extracto de búsqueda) |
| https://sourcegraph.com/blog/documentation-as-code (2026-10-21) | Docs como código: contenido, estilo y arquitectura | Leída (extracto de búsqueda) |
| Repo: `scripts/check_docs_consistency.py`, `scripts/check_docs_links.py`, `scripts/gen_docs_index.py`, `harness/tests/test_docs_*.py` | Gates existentes | Leídos |
| Repo: conteos reales (`.opencode/agents`, `.opencode/skills`, `harness/tests`, `.opencode/commands`) | Verdad de terreno | Medidos |

No se leyó el artículo completo de repowise; se usa el extracto. Los claims
sobre herramientas externas no se adoptan: solo se toma el principio.

## 2. Estado medido (antes)

| Claim | Fuente de verdad | Valor real | Doc antes |
|---|---|---|---|
| Agentes base | `.opencode/agents/*.md` sin `.agent.min.md` | 26 | README 26 ✔ |
| Skills | `.opencode/skills/*/SKILL.md` | 50 | README 50 ✔, **AGENTS.md 49 ✘** |
| Tests | suite local 11.137 | 8896 passed | README "8.8k+" ✔, **AGENTS.md "~7.7k" y "7686" ✘** |
| Comandos slash | `.opencode/commands` | 9 | README 9 ✔ |
| Enlaces rotos | `check_docs_links.py` | 0 en 887 archivos | ✔ |
| Índices generados | `gen_docs_index.py --check` | 0 cambios | ✔ |
| Estado CI | PR #49 / `main` | todo verde | **README "some legacy checks are red" ✘** |

## 3. Hipótesis evaluadas

Criterios: precisión (¿afirma algo falso?), cobertura del gate (¿lo detecta
una herramienta?), coste (líneas y riesgo de cambio).

- **H1 — Cifras obsoletas en AGENTS.md (doctrina que leen los agentes).**
  Confirmada: 49 skills, ~7.7k tests, "LanceDB opcional" y "Windows local 7686".
  Impacto alto: los agentes toman la cifra como verdad. Coste bajo.
- **H2 — Gate de consistencia ciego a AGENTS.md.** Confirmada: `PUBLIC_DOCS`
  no incluía AGENTS.md, por eso H1 pasó el gate durante varios ciclos.
  Añadirlo convierte H1 en regresión detectable (TDD: el test real falla en rojo
  antes de corregir).
- **H3 — README afirma CI con checks en rojo.** Confirmada y ya falsa desde
  PR #49. Sustituida por la política real de protección de `main`.
- **H4 — Enlaces internos rotos.** Rechazada: 0 rotos en 887 archivos.
- **H5 — Roadmap `estado.md` demasiado largo (límite ≤150).** Rechazada: 131
  líneas; no requiere cambio.
- **H6 — Referencias a rutas/comandos en backticks que ya no existen** (p. ej.
  `scripts/x.py` en README). No verificada a fondo: el gate actual solo valida
  enlaces Markdown, no rutas en código inline. Candidata a ciclo siguiente.

## 4. Gap analysis

1. Los conteos del README están protegidos por gate, los de AGENTS.md no lo estaban.
2. Las afirmaciones de estado de CI no tienen fuente verificable en el repo;
   se redactan como política estable (qué checks son requeridos), no como estado
   puntual, para que no caduquen con cada PR.
3. Falta drift de referencias `path` y `command` (marco repowise). No se implementa
   aquí: añade un escáner nuevo y su coste de mantenimiento supera el beneficio
   medido en este ciclo (regla SMP1: opción más simple que cumple).

## 5. Diseño elegido

- Gate: `PUBLIC_DOCS` incluye `AGENTS.md`. Una línea + un test de regresión.
- Docs: corregir cifras y el bloque CI del README; cifras de AGENTS.md alineadas
  con la medición de 11.137.
- Sin nuevos scripts ni dependencias.

Complejidad: O(1) por archivo en el gate (búsqueda de tokens); sin cambio.

## 6. No aplicado y motivo

- Spec nueva (`docs/specs/`): Δquality pequeña y Δcost ≈ 0 para un cambio de
  docs con gate existente; no cumple `Δquality > 0 ∧ Δcost < 0` con holgura.
- Escáner de drift `path`/`command` (H6): diferido (ver gap 3).
- Bump de versión: no aplica a correcciones documentales sin cambio de código
  funcional.
- Migración de changelog a `[Unreleased]`: el proyecto no usa esa convención; se
  respeta la existente (`## [versión]`).
