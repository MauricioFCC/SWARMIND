# Spec - /frontera adaptativo por stack, lenguaje y situación

> Estado: implementada (2026-12-28, ciclo 11.132).
> Dueño: `.opencode/commands/frontera.md`,
> `.opencode/skills/frontier-engineering/SKILL.md|SKILL.min.md`,
> `.opencode/skills/frontier-engineering/reference/project-adaptation.md`.
> Research: `docs/research/frontier-2026-12-28-frontera-adaptativa.md`.

## 1. Objetivo

Que `/frontera` ejecute el ciclo frontera completo adaptándose al lenguaje,
stack y convenciones reales del proyecto, sin exigir gates o ceremonia de un
stack ausente y sin perder su esencia: consulta frontera con fuentes,
documentación del proyecto y metodología/principios universales.

## 2. Diseño

- **Comando (`frontera.md`)**: ≤1200 chars; mantiene `$ARGUMENTS`, fases
  Load/Research/Design/Spec/TDD/Docs y snippets `frontier-engineering`,
  `plan.py`, `knowledge_catalog.py`, `publish.py`, `docs/research/frontier-`.
  Ordena leer `AGENTS.md`, README/docs, CI y manifiestos; delega la matriz de
  adaptación a `reference/project-adaptation.md` de la skill.
- **Referencia (`reference/project-adaptation.md`)**: matriz stack→gates
  (Python/Rust/JS-TS/Go/Java-C#/Ruby-PHP-C/C++/Shell-IaC-SQL/Docs-only),
  situaciones (monorepo, legacy sin tests, no algorítmico, docs-only,
  SWARMIND vs otro proyecto), anti-patrones y principios preservados
  (RSF/FRS, IDP, VER, SMP, honestidad, seguridad, docs).
- **Skill**: `SKILL.md`/`SKILL.min.md` enlazan la referencia; cierre y TDD usan
  gates del stack detectado; `O(·)`/fórmulas solo si aplica; docs/commit/
  publish condicionales a la convención real. Se regeneran `SKILL.spec.json`
  y digest del registry.
- **Compatibilidad**: comando global de OpenCode; no depende de scripts
  SWARMIND en proyectos ajenos (`si existen`; fallback local).

## 3. Criterios de aceptación

- **AC-FA1:** `pytest harness/tests/test_opencode_commands_contract.py
  harness/tests/test_frontier_command_adaptation.py -q` verde; comando
  ≤1200 chars, 6 fases y snippets de esencia conservados.
- **AC-FA2:** el comando incluye detección (`AGENTS.md`, `stack/lenguaje`),
  referencia de adaptación y prohibición de gates de otro lenguaje; sin gates
  Python fijos (`ruff-ratchet`, `pep649`) en la plantilla.
- **AC-FA3:** la referencia cubre al menos Python, Rust, JavaScript/TS, Go,
  Java, Ruby, Shell, Docs-only, monorepo, legacy, `O(·)` condicional y
  principios RSF/FRS, IDP, VER.
- **AC-FA4:** `validate_skills.py --strict`, `generate_skill_specs.py --check`
  y `hash_skills_registry.py --dry-run` sin drift; tests de skills verdes.
- **AC-FA5:** docs actualizadas (guía de comandos, `.opencode/README`, roadmap,
  CHANGELOG, MEJORAS, research/spec/ADR) y gates `xtask` en verde.

## 4. Límites honestos

- La detección se delega al agente que ejecuta el comando (lee archivos/CI);
  no se añade un binario nuevo porque `.opencode/` se propaga a proyectos sin
  `scripts/` de SWARMIND.
- Un stack desconocido o sin tests debe declarar supuestos y evidencia mínima;
  no se inventan comandos ni resultados.
