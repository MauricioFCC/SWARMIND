# Research - /frontera adaptativo por stack y proyecto (ciclo 11.132)

- Fecha: 2026-12-28
- Tarea: mejorar la ejecución y plantilla de `/frontera` para que se adapte a
  distintos lenguajes, stacks y situaciones sin perder su esencia: consulta
  frontera con fuentes, documentación del proyecto y metodología/principios
  universales.
- Fuentes leídas y verificadas con `webfetch` (2026-12-28):
  - [OpenCode Commands](https://opencode.ai/docs/commands/): comandos Markdown
    con `$ARGUMENTS`, frontmatter (`description`, `agent`, `model`, `subagent`)
    y precedencia proyecto > global; plantillas evaluadas antes de enviar el
    prompt.
  - [AGENTS.md](https://agents.md/): formato abierto para instrucciones de
    agentes por proyecto/subproyecto; el `AGENTS.md` más cercano manda; incluye
    setup, tests, estilo y comandos reales.
  - [Anthropic Agent Skills best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices):
    concisión, degrees of freedom (alta/media/baja), progressive disclosure,
    no asumir herramientas instaladas, `SKILL.md` < 500 líneas.
  - [SkillRouter (arXiv:2603.22455)](https://arxiv.org/abs/2603.22455):
    routing body-aware; el cuerpo de la skill aporta señal para seleccionar
    mejor la habilidad/herramienta.
  - [Diátaxis](https://diataxis.fr/): tutorial/how-to/reference/explanation;
    la documentación se organiza por necesidad del lector.
  - [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):
    convención de commits cuando el repo la adopta.
- Memoria (MEM): `knowledge_catalog.py search` consultado; resultado local
  relevante `architecture:dev-space-baseline-architecture-repo-docs-specs-0001-xtask-poliglota-md`
  (xtask poliglota como plano de control por markers de lenguaje), leído
  solo-lectura como prior art.

## 1. Hipótesis

- **H1 (adaptación por stack):** si `/frontera` detecta stack/lenguaje y
  convenciones desde `AGENTS.md`, README/docs, CI y manifiestos antes de
  ejecutar gates, se eliminan fallos por gates de otro lenguaje (ruff/vulture/
  pep649 en Rust/Go/JS) y se mantiene la evidencia real con los gates del repo.
- **H2 (progressive disclosure):** mantener el comando corto (≤1200 chars)
  con una matriz de adaptación en `reference/project-adaptation.md` de la skill
  preserva el presupuesto de contexto y evita hardcodear recetas en la
  plantilla (Anthropic best practices; SkillRouter body-aware).
- **H3 (esencia + docs reales):** conservar las 6 fases, el paper trail
  `docs/research/frontier-*`, la memoria y los principios universales
  (RSF/FRS, IDP, VER, SMP, honestidad) mientras docs/spec/ADR/commit/publish se
  aplican según la convención real del proyecto (o se declaran no aplicables).

Criterios: validez del comando en stacks no-Python, longitud/tokens,
trazabilidad de la esencia, tests contractuales y validación de skills.

## 2. Gap analysis (antes)

- `.opencode/commands/frontera.md` (1170 chars) exigía gates fijos de Python
  (`ruff`, `vulture`, `arquitectura+ratchet`, `complejidad`, `ruff-ratchet`,
  `preview`, `pep649`, `skills`) y `docs/specs/`/`CHANGELOG`/`roadmap`/
  `MEJORAS`/`ADR`/`publish.py` sin comprobar que existieran en el proyecto.
- `frontier-engineering/SKILL.md` repetía esos gates fijos en "Cierre" y
  "TDD adversarial"; un proyecto Rust/Go/JS/docs-only recibía instrucciones
  inválidas.
- No se mencionaba `AGENTS.md`, detección de manifiestos, docs-only, legacy,
  monorepo ni la regla de no ejecutar gates de un lenguaje ausente.
- No había guía de adaptación ni test que protegiera el comportamiento
  adaptativo (solo se comprobaban fases, snippets y longitud ≤1200).

## 3. Diseño

- Comando `/frontera`: conserva `$ARGUMENTS`, 6 fases, snippets obligatorios
  (`frontier-engineering`, `plan.py`, `knowledge_catalog.py`, `publish.py`,
  `docs/research/frontier-`) y **≤1200 chars**; añade detección de
  stack/lenguaje/docs y delega la matriz en `reference/project-adaptation.md`.
- Referencia de skill (`reference/project-adaptation.md`): matriz de stacks
  (Python, Rust, JS/TS, Go, Java/Kotlin/C#, Ruby/PHP/C/C++, Shell/IaC/SQL,
  Docs-only), situaciones (monorepo, legacy sin tests, tarea no algorítmica,
  docs-only, SWARMIND vs otro proyecto), anti-patrones y principios universales.
- Skill (`SKILL.md` + `SKILL.min.md`): enlace a la referencia, cierre con
  gates del stack detectado y checklist adaptativo; PEC y canon intactos.
- Tests: `test_frontier_command_adaptation.py` + contrato existente; skills
  validadas y spec/registry regenerados.

## 4. Lo no aplicado

- No se ejecutan gates reales de Rust/Go/JS en este repo Python; la adaptación
  se valida por contrato + revisión de la matriz (sin proyectos externos).
- No se modifica el contrato de otros comandos ni se añade un script de
  detección global: la detección vive en la instrucción/skill para funcionar
  también en proyectos donde solo se propaga `.opencode/`.
