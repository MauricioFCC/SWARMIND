# Spec — SSOT de docs y gate de consistencia (SP-09)

> Estado: **implementada** (2026-12-18, ciclo evidencia del harness).
> Dueño: `scripts/check_docs_consistency.py`, `harness/README.md`, `scripts/xtask.py`.
> Research: `docs/research/frontier-2026-12-18-harness-evidence.md`.

## 1. Objetivo

Eliminar el drift entre la documentación y el repositorio real (conteos de
agentes/skills, versión de Python, backend de memoria) y evitar que reaparezca
con un gate determinista.

## 2. Problema

`harness/README.md` (690 líneas) seguía declarando 21 agentes, 19 skills,
Python 3.10+ y «LanceDB obligatorio», cuando el repo tiene 26 agentes, 50
skills, Python 3.12+ y RuscaDB como único backend (ADR-0111). El README raíz ya
era correcto: dos verdades en la cara pública.

## 3. Diseño

`scripts/check_docs_consistency.py`:

- Cuenta agentes base (`*.md` sin `.agent.min.md`) y skills (`SKILL.md`) en
  `.opencode/`.
- Lee `pyproject.toml` (`requires-python`).
- Verifica:
  1. `README.md` declara `N agents` y `N skills` con los números reales.
  2. `README.md` declara Python 3.12+.
  3. `harness/README.md` no contiene claims legacy: `LanceDB` como memoria,
     `21 agentes`, `19 skills`, `Python 3.10`.
- Exit 0 si todo cuadra, 1 con incidencias, 2 si faltan archivos.

`harness/README.md` se reescribe corto (≤120 líneas) y veraz, delegando la
SSOT en el README raíz y `docs/`.

Gate `docs-consistency` en `scripts/xtask.py` (tipo gate).

## 4. Criterios de aceptación

- **AC-DD1** — El repo pasa el checker (exit 0); `harness/README.md` ≤120
  líneas y sin claims legacy.
- **AC-DD2** — Un README con número de agentes distinto al real → incidencia y
  exit 1 (mutación detectada).
- **AC-DD3** — Un `harness/README.md` que reintroduce `LanceDB` / `21 agentes`
  / `19 skills` / `Python 3.10` → incidencia.
- **AC-DD4** — `xtask check --only docs-consistency` está en verde y el gate
  aparece en la tabla de `xtask`.

## 5. Complejidad

O(|docs| + |archivos|) tiempo; O(1) memoria; sin dependencias.
